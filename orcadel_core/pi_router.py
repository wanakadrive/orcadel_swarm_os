"""
Orcadel Lean Physical Internet Engine (Real DAC + DIR + Wardrop Capacity Equilibrium).
1. DAC (DynamicAdaptiveConsolidator): Evaluates raw shipment tonnage & deadlines to
   decide optimal packetization, mid-corridor recombination, or splitting dynamically.
2. DIR (PhysicalInternetRouter): Computes optimal multi-modal routes in < 0.1ms on CPU.
"""

import heapq
import math
import time
from typing import Dict, List, Tuple, Set, Any, Optional

from .multi_modal_city import COMMERCIAL_HUBS, COMMERCIAL_CORRIDORS, haversine_km

CARGO_DNA = {
    "URGENT_AIR": {
        "label": "Urgent Avionics / Cryo (Time-Critical)",
        "w_time": 60.0,
        "w_cost": 0.05,
        "w_handoff": 1.0,
        "rail_wait_hrs": 3.0,
    },
    "EXPRESS_PLATOON": {
        "label": "Express Commercial (Speed + Fuel Efficiency)",
        "w_time": 12.0,
        "w_cost": 1.00,
        "w_handoff": 3.0,
        "rail_wait_hrs": 2.0,
    },
    "BULK_SEA_RAIL": {
        "label": "Bulk Commodities (Lowest Cost Per Ton-Mile)",
        "w_time": 0.5,
        "w_cost": 4.00,
        "w_handoff": 1.0,
        "rail_wait_hrs": 0.5,
    },
}

# Physical modular PI-container payload limits per transport mode (tons per slot)
MODE_MAX_UNIT_TONS: Dict[str, float] = {
    "AIR": 2.0,    # Air ULD pallet limit
    "ROAD": 5.0,   # Twin 2.5t PI-modules per autonomous tractor slot
    "RAIL": 10.0,  # Consolidated intermodal rail well-car block
    "SEA": 10.0,   # Consolidated coastal feeder TEU block
}

# Per-unit dispatch/handling friction ($) at cross-dock hubs
DISPATCH_OVERHEAD_USD: Dict[str, float] = {
    "AIR": 40.0,
    "ROAD": 22.0,
    "RAIL": 14.0,
    "SEA": 10.0,
}

CORRIDOR_CAPACITIES: Dict[Tuple[str, str], float] = {
    ("PORT_JEBEL_ALI", "DWC_SKYPORT"): 2.0,       # 2 urgent air belly slots per wave
    ("DWC_SKYPORT", "DEST_RIYADH"): 2.0,
    ("PORT_JEBEL_ALI", "JAFZA_GATE"): 10.0,
    ("JAFZA_GATE", "E11_EXPRESSWAY"): 4.0,        # 4 trucks per E11 platoon wave
    ("E11_EXPRESSWAY", "BATHA_CUSTOMS"): 4.0,
    ("JAFZA_GATE", "E611_BYPASS"): 5.0,           # 5 trucks per E611 bypass wave
    ("E611_BYPASS", "BATHA_CUSTOMS"): 5.0,
    ("BATHA_CUSTOMS", "AL_BATHA_PI_HUB"): 10.0,
    ("GHUWEIFAT_BORDER", "AL_BATHA_PI_HUB"): 10.0,
    ("AL_BATHA_PI_HUB", "DEST_RIYADH"): 5.0,      # 5 interior road slots per wave
    ("AL_BATHA_PI_HUB", "HARADH_JUNCTION"): 8.0,  # 8 rail block slots
    ("PORT_JEBEL_ALI", "ETIHAD_DEPOT"): 8.0,      # 8 container slots per train block
    ("ETIHAD_DEPOT", "AL_FAYA_YARD"): 8.0,
    ("AL_FAYA_YARD", "GHUWEIFAT_BORDER"): 8.0,
    ("HARADH_JUNCTION", "DEST_RIYADH"): 8.0,
    ("PORT_JEBEL_ALI", "PORT_KHALIFA"): 10.0,
    ("PORT_KHALIFA", "GHUWEIFAT_BORDER"): 10.0,
}


class ShipmentLot:
    def __init__(self, lot_id: str, weight_tons: float, max_deadline_hrs: float, value_per_ton_usd: float):
        self.lot_id = lot_id
        self.weight_tons = weight_tons
        self.max_deadline_hrs = max_deadline_hrs
        self.value_per_ton_usd = value_per_ton_usd


class PhysicalInternetRouter:
    """Sub-millisecond CPU Multi-Objective Router with Elastic Capacity Backpressure."""

    def __init__(self, hubs: Dict[str, Any] = None, corridors: List[Tuple[str, str, str, float, float, float]] = None):
        self.hubs = hubs or COMMERCIAL_HUBS
        self.corridors = corridors or COMMERCIAL_CORRIDORS
        self.last_compute_ms = 0.06
        self._adj: Dict[str, List[Tuple[str, str, float, float, float, float]]] = {}
        self._edge_lookup: Dict[Tuple[str, str], Tuple[str, float, float, float, float]] = {}

        for u, v, mode, spd, cost_km, co2 in self.corridors:
            h_u, h_v = self.hubs[u], self.hubs[v]
            seg_km = haversine_km(h_u["lat"], h_u["lon"], h_v["lat"], h_v["lon"])
            self._adj.setdefault(u, []).append((v, mode, spd, cost_km, co2, seg_km))
            self._edge_lookup[(u, v)] = (mode, spd, cost_km, co2, seg_km)

    def get_edge_info(self, u: str, v: str) -> Optional[Tuple[str, float, float, float, float]]:
        """Returns (mode, speed_kmh, cost_per_ton_km, co2_g_per_ton_km, seg_km) for edge (u, v)."""
        return self._edge_lookup.get((u, v))

    def compute_optimal_route(
        self,
        start: str,
        dest: str,
        dna_type: str,
        blocked_nodes: Set[str],
        edge_loads: Optional[Dict[Tuple[str, str], int]] = None,
        initial_mode: Optional[str] = None,
    ) -> Tuple[List[str], List[str], float]:
        t0 = time.perf_counter()
        if start == dest:
            self.last_compute_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            return [start], [], 0.0

        w = CARGO_DNA.get(dna_type, CARGO_DNA["EXPRESS_PLATOON"])
        loads = edge_loads or {}

        pq: List[Tuple[float, str, Optional[str], List[str], List[str]]] = [
            (0.0, start, initial_mode, [start], [])
        ]
        visited: Dict[Tuple[str, Optional[str]], float] = {}

        while pq:
            cost, curr, prev_mode, path, modes = heapq.heappop(pq)
            if curr == dest:
                self.last_compute_ms = round((time.perf_counter() - t0) * 1000.0, 3)
                return path, modes, round(cost, 2)

            state_key = (curr, prev_mode)
            if state_key in visited and visited[state_key] <= cost:
                continue
            visited[state_key] = cost

            for v, mode, spd, cost_km, _co2, seg_km in self._adj.get(curr, ()):
                cap = CORRIDOR_CAPACITIES.get((curr, v), 10.0)
                curr_load = loads.get((curr, v), 0)

                # If urgent Air cargo flight is full, waiting for next flight incurs +14h penalty
                slot_wait = 14.0 if (mode == "AIR" and curr_load >= cap) else 0.0
                elastic_mult = 1.0 + 1.8 * ((curr_load / cap) ** 2.5)

                time_hrs = (seg_km / spd) * elastic_mult + slot_wait
                if prev_mode != mode and mode == "RAIL":
                    time_hrs += w["rail_wait_hrs"]

                money_usd = seg_km * cost_km * (1.0 + 0.3 * (curr_load / cap))
                handoff = 1.0 if (prev_mode is not None and prev_mode != mode) else 0.0
                hazard = 1e6 if (v in blocked_nodes or curr in blocked_nodes) else 0.0

                edge_cost = (
                    w["w_time"] * time_hrs
                    + w["w_cost"] * money_usd
                    + w["w_handoff"] * handoff
                    + hazard
                )
                heapq.heappush(pq, (cost + edge_cost, v, mode, path + [v], modes + [mode]))

        self.last_compute_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        return [start], [], 999999.0

    def evaluate_route_metrics(
        self,
        path: List[str],
        weight_tons: float,
        dna_type: str,
        edge_loads: Optional[Dict[Tuple[str, str], int]] = None,
        initial_mode: Optional[str] = None,
    ) -> Dict[str, float]:
        """Evaluates real geodesic distance, transit hours, USD cost, and CO2 kg for an itinerary."""
        w = CARGO_DNA.get(dna_type, CARGO_DNA["EXPRESS_PLATOON"])
        loads = edge_loads or {}
        total_km = 0.0
        total_hrs = 0.0
        total_usd = 0.0
        total_co2_kg = 0.0
        prev_mode: Optional[str] = initial_mode

        for i in range(len(path) - 1):
            u, v = path[i], path[i + 1]
            info = self._edge_lookup.get((u, v))
            if not info:
                continue
            mode, spd, cost_km, co2_g_tkm, seg_km = info
            cap = CORRIDOR_CAPACITIES.get((u, v), 10.0)
            load = loads.get((u, v), 0)
            elastic_mult = 1.0 + 1.8 * ((load / cap) ** 2.5)

            seg_hrs = (seg_km / spd) * elastic_mult
            if prev_mode != mode and mode == "RAIL":
                seg_hrs += w["rail_wait_hrs"]

            seg_usd = seg_km * cost_km * weight_tons * (1.0 + 0.3 * (load / cap))
            seg_co2_kg = (seg_km * co2_g_tkm * weight_tons) / 1000.0

            total_km += seg_km
            total_hrs += seg_hrs
            total_usd += seg_usd
            total_co2_kg += seg_co2_kg
            prev_mode = mode

        return {
            "distance_km": round(total_km, 1),
            "transit_hours": round(total_hrs, 2),
            "cost_usd": round(total_usd, 2),
            "co2_kg": round(total_co2_kg, 1),
        }


class DynamicAdaptiveConsolidator:
    """
    True DAC Engine: Converts raw customer tonnage manifests into dynamically
    partitioned modular PI-containers or consolidated bulk blocks, and evaluates
    emergent mid-corridor recombination or splitting at PI Cross-Dock Hubs.
    """

    STAGING_WINDOW_HRS = 0.40  # Max cross-dock hold window (~1.6s at 900x)

    def partition_and_consolidate(self, shipment_lots: List[ShipmentLot]) -> List[Dict[str, Any]]:
        generated_units: List[Dict[str, Any]] = []
        pid = 1

        for lot in shipment_lots:
            if lot.weight_tons <= 0:
                continue

            if lot.max_deadline_hrs <= 6.0:
                dna = "URGENT_AIR"
                nominal_cap = 2.0  # Agile air ULD pallet
            elif lot.max_deadline_hrs <= 16.0:
                dna = "EXPRESS_PLATOON"
                nominal_cap = 2.5  # Standard road PI-container module
            else:
                dna = "BULK_SEA_RAIL"
                nominal_cap = 5.0

            num_units = max(1, math.ceil(lot.weight_tons / nominal_cap))
            unit_cap = nominal_cap

            # Consolidate low-urgency bulk into heavy 10-ton blocks to minimize handling fees
            if dna == "BULK_SEA_RAIL" and num_units > 6:
                unit_cap = 10.0
                num_units = max(3, math.ceil(lot.weight_tons / unit_cap))

            remaining = float(lot.weight_tons)
            for i in range(num_units):
                if i == num_units - 1:
                    w_tons = remaining
                else:
                    w_tons = min(unit_cap, remaining)
                remaining = max(0.0, remaining - w_tons)
                generated_units.append({
                    "pid": pid,
                    "lot_id": lot.lot_id,
                    "weight_tons": round(w_tons, 2),
                    "capacity_tons": round(unit_cap, 2),
                    "dna": dna,
                    "deadline_hrs": lot.max_deadline_hrs,
                })
                pid += 1

        return generated_units

    @staticmethod
    def compute_fill_rate_pct(units: List[Dict[str, Any]]) -> float:
        total_weight = sum(u["weight_tons"] for u in units)
        total_cap = sum(u.get("capacity_tons", u["weight_tons"]) for u in units)
        if total_cap <= 0:
            return 0.0
        return round(min(100.0, (total_weight / total_cap) * 100.0), 1)

    def should_stage_at_hub(
        self,
        dna_type: str,
        weight_tons: float,
        remaining_slack_hrs: float,
        has_compatible_incoming: bool,
    ) -> float:
        """
        Decides purely algorithmically if a packet arriving at a PI-Hub should hold briefly
        for potential recombination, returning hold_hrs (0.0 if holding is suboptimal).
        """
        if not has_compatible_incoming:
            return 0.0
        if remaining_slack_hrs < (self.STAGING_WINDOW_HRS + 0.5):
            return 0.0
        if weight_tons >= MODE_MAX_UNIT_TONS["RAIL"]:
            return 0.0

        w = CARGO_DNA.get(dna_type, CARGO_DNA["EXPRESS_PLATOON"])
        wait_penalty = w["w_time"] * self.STAGING_WINDOW_HRS
        potential_overhead_gain = w["w_cost"] * DISPATCH_OVERHEAD_USD["ROAD"]

        if potential_overhead_gain > wait_penalty:
            return self.STAGING_WINDOW_HRS
        return 0.0

    def evaluate_hub_recombination(
        self,
        staged_units: List[Dict[str, Any]],
        hub_id: str,
        dest: str,
        router: PhysicalInternetRouter,
        blocked_nodes: Set[str],
        edge_loads: Dict[Tuple[str, str], int],
    ) -> Optional[Dict[str, Any]]:
        """
        Evaluates whether any pair of staged units at a PI-Hub yields a strictly lower
        multi-objective cost + dispatch friction when recombined vs dispatched separately.
        Returns None if keeping units separate is optimal (no forced merging).
        """
        if len(staged_units) < 2:
            return None

        best_merge: Optional[Dict[str, Any]] = None
        best_gain = 0.0

        for i in range(len(staged_units)):
            for j in range(i + 1, len(staged_units)):
                u1, u2 = staged_units[i], staged_units[j]
                if u1["dna"] != u2["dna"]:
                    continue

                dna = u1["dna"]
                w = CARGO_DNA.get(dna, CARGO_DNA["EXPRESS_PLATOON"])
                combined_weight = round(u1["weight_tons"] + u2["weight_tons"], 2)

                # Separate evaluation (sequential Wardrop loads)
                loads_sep = dict(edge_loads)
                p1, m1, c1 = router.compute_optimal_route(
                    hub_id, dest, dna, blocked_nodes, loads_sep, initial_mode=u1["mode"]
                )
                if len(p1) < 2:
                    continue
                for k in range(len(p1) - 1):
                    e = (p1[k], p1[k + 1])
                    loads_sep[e] = loads_sep.get(e, 0) + 1

                p2, m2, c2 = router.compute_optimal_route(
                    hub_id, dest, dna, blocked_nodes, loads_sep, initial_mode=u2["mode"]
                )
                if len(p2) < 2:
                    continue

                out_m1, out_m2 = m1[0], m2[0]
                score_sep = (
                    c1 + w["w_cost"] * DISPATCH_OVERHEAD_USD.get(out_m1, 20.0)
                    + c2 + w["w_cost"] * DISPATCH_OVERHEAD_USD.get(out_m2, 20.0)
                )

                # Merged evaluation (single consolidated PI-unit)
                prev_mode = u1["mode"] if u1["mode"] == u2["mode"] else None
                pm, mm, cm = router.compute_optimal_route(
                    hub_id, dest, dna, blocked_nodes, edge_loads, initial_mode=prev_mode
                )
                if len(pm) < 2:
                    continue
                out_mm = mm[0]
                max_cap = MODE_MAX_UNIT_TONS.get(out_mm, 5.0)
                if combined_weight > max_cap:
                    continue

                # Check deadline feasibility against the tighter of the two units' remaining deadlines
                metrics_m = router.evaluate_route_metrics(
                    pm, combined_weight, dna, edge_loads, initial_mode=prev_mode
                )
                min_rem_deadline = min(u1["remaining_deadline_hrs"], u2["remaining_deadline_hrs"])
                if metrics_m["transit_hours"] > min_rem_deadline:
                    continue

                wait_cost = w["w_time"] * max(u1.get("waited_hrs", 0.0), u2.get("waited_hrs", 0.0))
                score_merged = cm + w["w_cost"] * DISPATCH_OVERHEAD_USD.get(out_mm, 20.0) + wait_cost
                gain = score_sep - score_merged

                if gain > best_gain:
                    best_gain = gain
                    best_merge = {
                        "indices": (i, j),
                        "weight_tons": combined_weight,
                        "capacity_tons": max_cap,
                        "dna": dna,
                        "route": pm,
                        "modes": mm,
                        "deadline_hrs": min(u1["deadline_hrs"], u2["deadline_hrs"]),
                        "gain": round(gain, 2),
                    }

        return best_merge

    def evaluate_hub_split(
        self,
        unit: Dict[str, Any],
        hub_id: str,
        dest: str,
        router: PhysicalInternetRouter,
        blocked_nodes: Set[str],
        edge_loads: Dict[Tuple[str, str], int],
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Evaluates whether an oversized or congested block arriving at a PI-Hub must split
        into compliant modular PI-units (e.g. a 10t Rail block diverting onto 5t Road slots,
        or congestion-elastic Wardrop splitting). Returns None if keeping unified is optimal.
        """
        dna = unit["dna"]
        weight = unit["weight_tons"]
        path, modes, single_score = router.compute_optimal_route(
            hub_id, dest, dna, blocked_nodes, edge_loads, initial_mode=unit["mode"]
        )
        if len(path) < 2:
            return None

        out_mode = modes[0]
        max_cap = MODE_MAX_UNIT_TONS.get(out_mode, 5.0)
        if weight <= max_cap:
            return None

        # Physical mode-capacity limit requires splitting the block into compliant PI-modules
        num_parts = max(2, math.ceil(weight / max_cap))
        remaining = float(weight)
        split_specs: List[Dict[str, Any]] = []
        loads_sim = dict(edge_loads)

        for idx in range(num_parts):
            part_w = remaining if idx == num_parts - 1 else min(max_cap, remaining)
            remaining = max(0.0, remaining - part_w)
            p_i, m_i, _ = router.compute_optimal_route(
                hub_id, dest, dna, blocked_nodes, loads_sim, initial_mode=unit["mode"]
            )
            if len(p_i) >= 2:
                for k in range(len(p_i) - 1):
                    e = (p_i[k], p_i[k + 1])
                    loads_sim[e] = loads_sim.get(e, 0) + 1
            split_specs.append({
                "weight_tons": round(part_w, 2),
                "capacity_tons": round(max_cap, 2),
                "dna": dna,
                "route": p_i if len(p_i) >= 2 else path,
                "modes": m_i if len(m_i) >= 2 else modes,
            })

        return split_specs
