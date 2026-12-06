"""
Orcadel Lean Physical Internet Simulation Bridge.
Uses DynamicAdaptiveConsolidator (DAC) to partition/group raw shipment manifests,
PhysicalInternetRouter (DIR) to route them across Sea, Road, Rail, and Air,
mid-corridor PI-Hub recombination/splitting at AL_BATHA_PI_HUB,
and PlatoonController / KineticTransshipmentEKF for edge safety physics.
"""

import math
import time
from typing import Dict, List, Any, Set, Tuple, Optional

from .network import HUBS, CORRIDORS
from orcadel_core.pi_router import (
    PhysicalInternetRouter,
    DynamicAdaptiveConsolidator,
    ShipmentLot,
    MODE_MAX_UNIT_TONS,
)
from orcadel_core.liquid_platooning import (
    PlatoonController,
    KineticTransshipmentEKF,
)

# 1 real second = 900 simulated seconds (15 simulated minutes).
# At 900x: 849 km Air (750 km/h) ~ 4.5s, 950 km Road (90 km/h) ~ 42s, Sea+Rail ~ 88s.
SIM_TIME_SCALE = 900.0

MODE_PROPERTIES = {
    "SEA": {"speed_kmh": 22.0, "color": "#06b6d4", "alt": 0.0},
    "ROAD": {"speed_kmh": 90.0, "color": "#3b82f6", "alt": 5.0},
    "RAIL": {"speed_kmh": 70.0, "color": "#f59e0b", "alt": 5.0},
    "AIR": {"speed_kmh": 140.0, "color": "#a855f7", "alt": 150.0},
}

MANIFEST_PRESETS = {
    "MIXED": [
        ShipmentLot("AVIONICS_A", weight_tons=4.0, max_deadline_hrs=5.0, value_per_ton_usd=120000),
        ShipmentLot("RETAIL_B", weight_tons=25.0, max_deadline_hrs=12.0, value_per_ton_usd=18000),
        ShipmentLot("INDUSTRIAL_C", weight_tons=40.0, max_deadline_hrs=36.0, value_per_ton_usd=3000),
    ],
    "URGENT": [
        ShipmentLot("MEDICAL_CRYO", weight_tons=12.0, max_deadline_hrs=4.5, value_per_ton_usd=250000),
    ],
    "STEEL": [
        ShipmentLot("STRUCTURAL_STEEL", weight_tons=80.0, max_deadline_hrs=48.0, value_per_ton_usd=900),
    ],
}


class SimPacket:
    def __init__(
        self,
        pid: int,
        dna: str,
        weight_tons: float,
        capacity_tons: float,
        deadline_hrs: float,
        route: List[str],
        modes: List[str],
        hubs: Dict[str, Any],
        router: PhysicalInternetRouter,
        initial_progress: Optional[float] = None,
        elapsed_hrs: float = 0.0,
        merged_from: Optional[List[int]] = None,
        split_from: Optional[int] = None,
    ):
        self.pid = pid
        self.dna = dna
        self.weight_tons = weight_tons
        self.capacity_tons = capacity_tons
        self.deadline_hrs = deadline_hrs
        self.elapsed_hrs = elapsed_hrs
        self.merged_from = merged_from or []
        self.split_from = split_from
        self.route = route
        self.modes = modes
        self.route_idx = 0
        self.from_node = route[0]
        self.to_node = route[1]
        self.mode = modes[0] if modes else "ROAD"
        self.is_transcontinental = self.mode == "AIR" and self.to_node == "DEST_RIYADH"
        self.color_hex = self._pick_color()
        self.progress = (pid % 4) * 0.03 if initial_progress is None else initial_progress
        edge_info = router.get_edge_info(self.from_node, self.to_node)
        self.speed_kmh = edge_info[1] if edge_info else MODE_PROPERTIES[self.mode]["speed_kmh"]
        self.assembled = False
        self.is_queued = False
        self.is_staging = False
        self.stage_hub: Optional[str] = None
        self.stage_waited_hrs = 0.0
        self.stage_max_hrs = 0.0
        self.lat = 0.0
        self.lon = 0.0
        self.alt = 0.0
        self.heading = 0.0
        self.update_geodesic_pose(hubs)

    def _pick_color(self) -> str:
        if self.dna == "EXPRESS_PLATOON" and self.mode == "ROAD" and self.pid % 2 == 0:
            return "#facc15"
        return MODE_PROPERTIES.get(self.mode, {}).get("color", "#3b82f6")

    def update_geodesic_pose(self, hubs: Dict[str, Any]):
        n1 = hubs[self.from_node]
        n2 = hubs[self.to_node]
        self.lat = n1["lat"] + (n2["lat"] - n1["lat"]) * self.progress
        self.lon = n1["lon"] + (n2["lon"] - n1["lon"]) * self.progress

        if self.is_transcontinental:
            climb = math.sin(self.progress * math.pi)
            self.alt = 300.0 + climb * 8200.0
        else:
            self.alt = MODE_PROPERTIES[self.mode]["alt"]

        d_lon = n2["lon"] - n1["lon"]
        d_lat = n2["lat"] - n1["lat"]
        self.heading = (math.degrees(math.atan2(d_lon, d_lat)) + 360.0) % 360.0


class OrcadelSimulationBridge:
    def __init__(self):
        self.hubs = HUBS
        self.corridors = CORRIDORS
        self.dac = DynamicAdaptiveConsolidator()
        self.router = PhysicalInternetRouter(self.hubs)
        self.platoon_controller = PlatoonController()
        self.ekf = KineticTransshipmentEKF()
        self.blocked_edges: Set[str] = set()
        self.vehicles: List[SimPacket] = []
        self._next_pid = 1
        self.active_manifest_key = "MIXED"
        self.assembled_count = 0
        self.recombined_count = 0
        self.split_count = 0
        self.fill_rate_pct = 100.0
        self.active_alert: Optional[Dict[str, Any]] = None
        self._alert_seq = 0
        self._alert_expires_at = 0.0
        self._last_handoff_key: Optional[Tuple[int, str]] = None
        self.platoon_lasers: List[List[float]] = []
        self.edge_physics: Dict[str, Any] = self.platoon_controller.step(0.016)
        self.edge_physics.update(self.ekf.step(0.033))
        self.edge_physics["active_platoons"] = 0
        self.manifest_metrics: Dict[str, Any] = {}
        self.decision_reason = "DAC + DIR Active: Partitioning 69t Mixed Manifest across Air, Road, Rail & Sea."
        self.init_vehicles("MIXED")

    def _get_blocked_nodes(self) -> Set[str]:
        nodes: Set[str] = set()
        if "E11" in self.blocked_edges:
            nodes.add("E11_EXPRESSWAY")
        if "PORT" in self.blocked_edges:
            nodes.add("PORT_KHALIFA")
        if "RAIL" in self.blocked_edges:
            nodes.add("HARADH_JUNCTION")
        return nodes

    def _get_live_edge_loads(self, exclude_pids: Optional[Set[int]] = None) -> Dict[Tuple[str, str], int]:
        loads: Dict[Tuple[str, str], int] = {}
        excluded = exclude_pids or set()
        for v in self.vehicles:
            if not v.assembled and v.pid not in excluded:
                for i in range(v.route_idx, len(v.route) - 1):
                    edge = (v.route[i], v.route[i + 1])
                    loads[edge] = loads.get(edge, 0) + 1
        return loads

    def _recompute_fill_rate(self):
        total_w = sum(v.weight_tons for v in self.vehicles)
        total_c = sum(v.capacity_tons for v in self.vehicles)
        self.fill_rate_pct = round(min(100.0, (total_w / total_c) * 100.0), 1) if total_c > 0 else 0.0

    def _recompute_manifest_metrics(self):
        total_tons = 0.0
        total_cost = 0.0
        total_co2 = 0.0
        weighted_hrs = 0.0
        mode_counts: Dict[str, int] = {"AIR": 0, "ROAD": 0, "RAIL": 0, "SEA": 0}
        loads = self._get_live_edge_loads()

        for v in self.vehicles:
            m = self.router.evaluate_route_metrics(v.route, v.weight_tons, v.dna, loads)
            total_tons += v.weight_tons
            total_cost += m["cost_usd"]
            total_co2 += m["co2_kg"]
            weighted_hrs += m["transit_hours"] * v.weight_tons
            mode_counts[v.mode] = mode_counts.get(v.mode, 0) + 1

        avg_hrs = round(weighted_hrs / total_tons, 1) if total_tons > 0 else 0.0
        self.manifest_metrics = {
            "total_tons": round(total_tons, 1),
            "total_cost_usd": round(total_cost, 0),
            "total_co2_kg": round(total_co2, 0),
            "avg_transit_hours": avg_hrs,
            "mode_counts": mode_counts,
        }

    def _emit_alert(self, lon: float, lat: float, title: str, reason: str):
        self._alert_seq += 1
        self._alert_expires_at = time.monotonic() + 5.2
        self.active_alert = {
            "id": self._alert_seq,
            "lon": lon,
            "lat": lat,
            "title": title,
            "reason": reason,
        }

    def init_vehicles(self, manifest_key: str = None):
        if manifest_key and manifest_key in MANIFEST_PRESETS:
            self.active_manifest_key = manifest_key

        self.assembled_count = 0
        self.recombined_count = 0
        self.split_count = 0
        self.vehicles = []
        self._last_handoff_key = None
        blocked = self._get_blocked_nodes()
        edge_loads: Dict[Tuple[str, str], int] = {}

        lots = MANIFEST_PRESETS[self.active_manifest_key]
        total_tons = sum(l.weight_tons for l in lots)
        dac_units = self.dac.partition_and_consolidate(lots)

        mode_summary: Dict[str, int] = {}
        max_pid = 0
        for unit in dac_units:
            path, modes, _ = self.router.compute_optimal_route(
                "PORT_JEBEL_ALI", "DEST_RIYADH", unit["dna"], blocked, edge_loads
            )
            if len(path) >= 2:
                for i in range(len(path) - 1):
                    edge = (path[i], path[i + 1])
                    edge_loads[edge] = edge_loads.get(edge, 0) + 1
                self.vehicles.append(
                    SimPacket(
                        unit["pid"],
                        unit["dna"],
                        unit["weight_tons"],
                        unit["capacity_tons"],
                        unit["deadline_hrs"],
                        path,
                        modes,
                        self.hubs,
                        self.router,
                    )
                )
                max_pid = max(max_pid, unit["pid"])
                m0 = modes[0] if modes else "ROAD"
                mode_summary[m0] = mode_summary.get(m0, 0) + 1

        self._next_pid = max_pid + 1
        self._recompute_fill_rate()
        self._recompute_manifest_metrics()
        split_str = ", ".join(f"{cnt} {m}" for m, cnt in mode_summary.items())
        self.decision_reason = (
            f"DAC processed {total_tons:.0f}t [{self.active_manifest_key}] -> "
            f"Formed {len(self.vehicles)} optimal units ({split_str}) in {self.router.last_compute_ms}ms."
        )

    def _reroute_affected_vehicles(self, blocked_nodes: Set[str]):
        for v in self.vehicles:
            if v.assembled:
                continue

            remaining_nodes = v.route[v.route_idx + 1:]
            if not any(bn in remaining_nodes for bn in blocked_nodes):
                continue

            # Vehicles already committed inside the blocked segment stay on it and queue realistically
            if v.to_node in blocked_nodes and v.progress > 0.35:
                continue

            edge_loads = self._get_live_edge_loads(exclude_pids={v.pid})

            if v.to_node in blocked_nodes:
                new_path, new_modes, _ = self.router.compute_optimal_route(
                    v.from_node, "DEST_RIYADH", v.dna, blocked_nodes, edge_loads
                )
                if len(new_path) >= 2:
                    switched_first_edge = new_path[1] != v.to_node
                    v.route = new_path
                    v.modes = new_modes
                    v.route_idx = 0
                    v.from_node = v.route[0]
                    v.to_node = v.route[1]
                    v.mode = v.modes[0]
                    v.is_transcontinental = v.mode == "AIR" and v.to_node == "DEST_RIYADH"
                    v.color_hex = v._pick_color()
                    if switched_first_edge:
                        v.progress = 0.0
                    v.update_geodesic_pose(self.hubs)
            else:
                tail_path, tail_modes, _ = self.router.compute_optimal_route(
                    v.to_node, "DEST_RIYADH", v.dna, blocked_nodes, edge_loads, initial_mode=v.mode
                )
                if len(tail_path) >= 2:
                    v.route = v.route[:v.route_idx + 1] + tail_path[1:]
                    v.modes = v.modes[:v.route_idx + 1] + tail_modes

        self._recompute_manifest_metrics()

    def block_edge(self, edge_key: str, active: bool = True):
        if active:
            self.blocked_edges.add(edge_key)
            blocked_nodes = self._get_blocked_nodes()

            if edge_key == "E11":
                self._emit_alert(
                    55.045,
                    24.935,
                    "STRAY COMMUTER TRAFFIC ON E11 (+45m DELAY)",
                    "DIR Router dynamically diverting platoons via E611 & Rail",
                )
                self.decision_reason = (
                    "E11 Congested -> Wardrop Equilibrium shifted excess trucks to E611 & Etihad Rail."
                )
            elif edge_key == "PORT":
                self._emit_alert(
                    54.720,
                    24.840,
                    "SEA CHANNEL CONGESTION AT KHALIFA BERTH",
                    "DIR Router shifting bulk cargo onto Etihad Rail Depot",
                )
                self.decision_reason = (
                    "Sea Channel Locked -> Bulk Economy shifted to direct Etihad Rail."
                )
            elif edge_key == "RAIL":
                self._emit_alert(
                    49.060,
                    24.140,
                    "RAIL CORRIDOR DISRUPTION AT HARADH JUNCTION",
                    "DIR+DAC diverting rail blocks onto Al Batha PI-Hub -> Road",
                )
                self.decision_reason = (
                    "Haradh Rail Blocked -> Al Batha PI-Hub splitting 10t blocks onto 5t Road PI-modules."
                )

            self._reroute_affected_vehicles(blocked_nodes)
        else:
            self.blocked_edges.discard(edge_key)
            for v in self.vehicles:
                if v.is_queued and v.to_node not in self._get_blocked_nodes():
                    v.is_queued = False
            if not self.blocked_edges:
                self.active_alert = None
                self.decision_reason = "All corridors clear -> Normal multi-modal DIR+DAC equilibrium restored."
            else:
                self.decision_reason = f"Corridor {edge_key} cleared; remaining hazards: {', '.join(sorted(self.blocked_edges))}."

    def clear_blocks(self):
        self.blocked_edges.clear()
        self.active_alert = None
        for v in self.vehicles:
            v.is_queued = False
        self.decision_reason = "All corridors clear -> Normal multi-modal DIR+DAC equilibrium restored."

    def _has_compatible_incoming_to_hub(self, v: SimPacket, hub_id: str) -> bool:
        for other in self.vehicles:
            if other.pid == v.pid or other.assembled:
                continue
            if other.dna != v.dna:
                continue
            if other.is_staging and other.stage_hub == hub_id:
                return True
            remaining = other.route[other.route_idx:]
            if hub_id in remaining and other.weight_tons + v.weight_tons <= MODE_MAX_UNIT_TONS["RAIL"]:
                return True
        return False

    def _handle_recombination_hub_arrival(self, v: SimPacket, hub_id: str, blocked_nodes: Set[str]) -> bool:
        """
        Evaluates optional splitting or staging/recombination when a packet enters a PI-Hub.
        Returns True if the vehicle list was mutated (split occurred) so caller avoids further step updates.
        """
        edge_loads = self._get_live_edge_loads(exclude_pids={v.pid})
        unit_dict = {
            "pid": v.pid,
            "dna": v.dna,
            "weight_tons": v.weight_tons,
            "mode": v.mode,
            "deadline_hrs": v.deadline_hrs,
            "remaining_deadline_hrs": max(0.5, v.deadline_hrs - v.elapsed_hrs),
        }

        # 1. Check if downstream mode constraints require splitting this block
        split_specs = self.dac.evaluate_hub_split(
            unit_dict, hub_id, "DEST_RIYADH", self.router, blocked_nodes, edge_loads
        )
        if split_specs:
            idx = self.vehicles.index(v)
            children: List[SimPacket] = []
            for spec in split_specs:
                child = SimPacket(
                    pid=self._next_pid,
                    dna=spec["dna"],
                    weight_tons=spec["weight_tons"],
                    capacity_tons=spec["capacity_tons"],
                    deadline_hrs=v.deadline_hrs,
                    route=spec["route"],
                    modes=spec["modes"],
                    hubs=self.hubs,
                    router=self.router,
                    initial_progress=0.0,
                    elapsed_hrs=v.elapsed_hrs,
                    split_from=v.pid,
                )
                self._next_pid += 1
                children.append(child)

            self.vehicles[idx:idx + 1] = children
            self.split_count += 1
            self._recompute_fill_rate()
            self._recompute_manifest_metrics()

            hub = self.hubs[hub_id]
            parts_str = "+".join(f"{c.weight_tons:g}t" for c in children)
            self.decision_reason = (
                f"PI-Hub Split at {hub_id}: Unit #{v.pid} ({v.weight_tons:g}t) "
                f"split into {len(children)}×{children[0].mode} modules ({parts_str})."
            )
            self._emit_alert(
                hub["lon"],
                hub["lat"],
                f"PI-HUB SPLIT: #{v.pid} ({v.weight_tons:g}t → {parts_str})",
                f"DIR+DAC adapted oversized block to {children[0].mode} slot limits",
            )
            return True

        # 2. Check if packet should stage briefly to recombine with incoming compatible cargo
        remaining_slack = v.deadline_hrs - v.elapsed_hrs - 5.5
        has_partner = self._has_compatible_incoming_to_hub(v, hub_id)
        hold_hrs = self.dac.should_stage_at_hub(v.dna, v.weight_tons, remaining_slack, has_partner)
        if hold_hrs > 0.0:
            v.is_staging = True
            v.stage_hub = hub_id
            v.stage_waited_hrs = 0.0
            v.stage_max_hrs = hold_hrs
            v.speed_kmh = 0.0
        return False

    def _process_hub_recombinations(self, hub_id: str, blocked_nodes: Set[str]):
        staged = [v for v in self.vehicles if not v.assembled and v.is_staging and v.stage_hub == hub_id]
        if len(staged) < 2:
            return

        while len(staged) >= 2:
            staged_dicts = [
                {
                    "pid": sv.pid,
                    "dna": sv.dna,
                    "weight_tons": sv.weight_tons,
                    "mode": sv.mode,
                    "deadline_hrs": sv.deadline_hrs,
                    "remaining_deadline_hrs": max(0.5, sv.deadline_hrs - sv.elapsed_hrs),
                    "waited_hrs": sv.stage_waited_hrs,
                }
                for sv in staged
            ]
            exclude_pids = {sv.pid for sv in staged}
            edge_loads = self._get_live_edge_loads(exclude_pids=exclude_pids)
            merge_plan = self.dac.evaluate_hub_recombination(
                staged_dicts, hub_id, "DEST_RIYADH", self.router, blocked_nodes, edge_loads
            )
            if not merge_plan:
                break

            i, j = merge_plan["indices"]
            v1, v2 = staged[i], staged[j]
            merged = SimPacket(
                pid=self._next_pid,
                dna=merge_plan["dna"],
                weight_tons=merge_plan["weight_tons"],
                capacity_tons=merge_plan["capacity_tons"],
                deadline_hrs=merge_plan["deadline_hrs"],
                route=merge_plan["route"],
                modes=merge_plan["modes"],
                hubs=self.hubs,
                router=self.router,
                initial_progress=0.0,
                elapsed_hrs=max(v1.elapsed_hrs, v2.elapsed_hrs),
                merged_from=[v1.pid, v2.pid],
            )
            self._next_pid += 1

            self.vehicles = [pkt for pkt in self.vehicles if pkt.pid not in (v1.pid, v2.pid)]
            self.vehicles.append(merged)
            self.recombined_count += 1
            self._recompute_fill_rate()
            self._recompute_manifest_metrics()

            hub = self.hubs[hub_id]
            self.decision_reason = (
                f"PI-Hub Recombination at {hub_id}: #{v1.pid} ({v1.weight_tons:g}t) + "
                f"#{v2.pid} ({v2.weight_tons:g}t) -> #{merged.pid} ({merged.weight_tons:g}t {merged.mode}, "
                f"score -{merge_plan['gain']})."
            )
            self._emit_alert(
                hub["lon"],
                hub["lat"],
                f"PI-HUB RECOMBINATION: #{v1.pid}+#{v2.pid} → #{merged.pid} ({merged.weight_tons:g}t)",
                f"DAC+DIR cut slot congestion & dispatch overhead onto {merged.mode}",
            )

            staged = [v for v in self.vehicles if not v.assembled and v.is_staging and v.stage_hub == hub_id]

    def step(self, dt: float = 0.033):
        if self.active_alert and time.monotonic() > self._alert_expires_at:
            self.active_alert = None

        blocked_nodes = self._get_blocked_nodes()
        sim_hours_dt = (dt * SIM_TIME_SCALE) / 3600.0
        handoff_active = False

        # Process any staged packets at recombination hubs
        for hub_id, hub_data in self.hubs.items():
            if hub_data.get("can_recombine"):
                self._process_hub_recombinations(hub_id, blocked_nodes)

        # Group active ROAD units by edge so CBF & platoon lasers operate on real corridor platoons
        road_edge_groups: Dict[Tuple[str, str], List[SimPacket]] = {}
        for v in self.vehicles:
            if not v.assembled and not v.is_staging and v.mode == "ROAD":
                road_edge_groups.setdefault((v.from_node, v.to_node), []).append(v)

        platoon_lasers: List[List[float]] = []
        active_platoon_count = 0
        min_platoon_gap = 1.20
        lead_mps_sample = 25.0
        follow_mps_sample = 25.0

        for _edge, group in road_edge_groups.items():
            if len(group) < 2:
                continue
            group.sort(key=lambda pkt: pkt.progress, reverse=True)
            for idx in range(len(group) - 1):
                lead = group[idx]
                follow = group[idx + 1]
                edge_info = self.router.get_edge_info(lead.from_node, lead.to_node)
                seg_km = edge_info[4] if edge_info else 50.0
                sep_km = max(0.0, (lead.progress - follow.progress) * seg_km)
                if sep_km < 6.0:
                    active_platoon_count += 1
                    platoon_lasers.append([follow.lon, follow.lat, lead.lon, lead.lat])
                    lead_mps_sample = lead.speed_kmh / 3.6
                    follow_mps_sample = follow.speed_kmh / 3.6
                    if lead.is_queued:
                        min_platoon_gap = max(min_platoon_gap, 4.5)
                        safe_v = self.platoon_controller.cbf.max_safe_follower_speed(
                            min_platoon_gap, lead_mps_sample
                        )
                        follow.speed_kmh = min(follow.speed_kmh, safe_v * 3.6)

        self.platoon_lasers = platoon_lasers
        platoon_stats = self.platoon_controller.step(
            dt=dt,
            v_lead_mps=lead_mps_sample,
            v_follow_mps=follow_mps_sample,
            target_gap_m=min_platoon_gap,
        )

        # Iterate over a snapshot because hub arrivals can split/recombine vehicles
        for v in list(self.vehicles):
            if v not in self.vehicles or v.assembled:
                continue

            v.elapsed_hrs += sim_hours_dt

            if v.is_staging:
                v.stage_waited_hrs += sim_hours_dt
                if v.stage_waited_hrs >= v.stage_max_hrs:
                    v.is_staging = False
                    v.stage_hub = None
                else:
                    continue

            if v.to_node in blocked_nodes and v.progress > 0.45:
                v.is_queued = True
                v.speed_kmh = max(0.0, v.speed_kmh - 140.0 * dt)
                continue

            v.is_queued = False
            v.is_transcontinental = v.mode == "AIR" and v.to_node == "DEST_RIYADH"
            edge_info = self.router.get_edge_info(v.from_node, v.to_node)
            seg_km = edge_info[4] if edge_info else 50.0
            target_spd = edge_info[1] if edge_info else MODE_PROPERTIES[v.mode]["speed_kmh"]

            accel = 350.0 if v.is_transcontinental else 120.0
            if v.speed_kmh < target_spd:
                v.speed_kmh = min(target_spd, v.speed_kmh + accel * dt)
            else:
                v.speed_kmh = max(target_spd, v.speed_kmh - accel * dt)

            progress_delta = (v.speed_kmh * sim_hours_dt) / max(0.5, seg_km)
            v.progress += progress_delta

            # Step 4-state EKF when approaching an intermodal transshipment hub
            if v.progress >= 0.85 and v.route_idx + 1 < len(v.modes):
                next_mode = v.modes[v.route_idx + 1]
                if next_mode != v.mode:
                    handoff_key = (v.pid, v.to_node)
                    if self._last_handoff_key != handoff_key:
                        self.ekf.reset_approach()
                        self._last_handoff_key = handoff_key
                    handoff_active = True

            if v.progress >= 1.0:
                v.progress = 0.0
                v.route_idx += 1
                if v.route_idx >= len(v.route) - 1:
                    v.assembled = True
                    v.speed_kmh = 0.0
                    v.lat = self.hubs["DEST_RIYADH"]["lat"]
                    v.lon = self.hubs["DEST_RIYADH"]["lon"]
                    v.alt = self.hubs["DEST_RIYADH"]["alt"]
                    self.assembled_count += 1
                    continue
                v.from_node = v.route[v.route_idx]
                v.to_node = v.route[v.route_idx + 1]
                v.mode = v.modes[min(len(v.modes) - 1, v.route_idx)]
                v.is_transcontinental = v.mode == "AIR" and v.to_node == "DEST_RIYADH"
                v.color_hex = v._pick_color()

                if self.hubs.get(v.from_node, {}).get("can_recombine"):
                    mutated = self._handle_recombination_hub_arrival(v, v.from_node, blocked_nodes)
                    if mutated:
                        continue

            v.update_geodesic_pose(self.hubs)

        ekf_stats = self.ekf.step(dt if handoff_active else dt * 0.5)
        self.edge_physics = {
            **platoon_stats,
            **ekf_stats,
            "active_platoons": active_platoon_count,
        }

    def get_telemetry_payload(self) -> Dict[str, Any]:
        vehicle_list = []
        for v in self.vehicles:
            vehicle_list.append({
                "id": v.pid,
                "dna": v.dna,
                "weight_tons": v.weight_tons,
                "mode": v.mode,
                "lat": round(v.lat, 6),
                "lon": round(v.lon, 6),
                "alt": round(v.alt, 1),
                "heading": round(v.heading, 1),
                "speed_kmh": round(v.speed_kmh, 1),
                "assembled": v.assembled,
                "is_queued": v.is_queued,
                "is_staging": v.is_staging,
                "merged_from": v.merged_from,
                "split_from": v.split_from,
                "is_transcontinental": v.is_transcontinental,
                "color": v.color_hex,
            })

        return {
            "vehicles": vehicle_list,
            "total_packets": len(self.vehicles),
            "assembled_count": self.assembled_count,
            "recombined_count": self.recombined_count,
            "split_count": self.split_count,
            "fill_rate_pct": self.fill_rate_pct,
            "active_manifest": self.active_manifest_key,
            "manifest_metrics": self.manifest_metrics,
            "blocked_edges": list(self.blocked_edges),
            "platoon_lasers": self.platoon_lasers,
            "edge_physics": self.edge_physics,
            "alert_event": self.active_alert,
            "router_cpu_ms": self.router.last_compute_ms,
            "decision_reason": self.decision_reason,
            "hubs": [
                {
                    "id": k,
                    "name": h["name"],
                    "lat": h["lat"],
                    "lon": h["lon"],
                    "alt": h["alt"],
                    "color": h["color"],
                    "type": h["type"],
                    "can_recombine": bool(h.get("can_recombine", False)),
                }
                for k, h in self.hubs.items()
            ],
            "corridors": [
                {
                    "from_hub": u,
                    "to_hub": v,
                    "mode": m,
                    "coords": [
                        [self.hubs[u]["lon"], self.hubs[u]["lat"]],
                        [self.hubs[v]["lon"], self.hubs[v]["lat"]],
                    ],
                }
                for u, v, m, _ in self.corridors
            ],
        }
