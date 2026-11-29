"""
Orcadel Lean Physical Internet Simulation Bridge.
Routes 20 cargo packets dynamically using PhysicalInternetRouter (DIR + DAC + Wardrop Equilibrium).
"""

import math
from typing import Dict, List, Any, Set, Tuple

from .network import HUBS, CORRIDORS
from orcadel_core.pi_router import PhysicalInternetRouter

MODE_PROPERTIES = {
    "SEA": {"speed_kmh": 22.0, "step": 0.0007, "color": "#06b6d4", "alt": 0.0},
    "ROAD": {"speed_kmh": 90.0, "step": 0.0032, "color": "#3b82f6", "alt": 5.0},
    "RAIL": {"speed_kmh": 70.0, "step": 0.0024, "color": "#f59e0b", "alt": 5.0},
    "AIR": {"speed_kmh": 140.0, "step": 0.0052, "color": "#a855f7", "alt": 150.0},
}


class SimPacket:
    def __init__(self, pid: int, dna: str, route: List[str], modes: List[str]):
        self.pid = pid
        self.dna = dna
        self.route = route
        self.modes = modes
        self.route_idx = 0
        self.from_node = route[0]
        self.to_node = route[1]
        self.mode = modes[0] if modes else "ROAD"
        self.is_transcontinental = (self.mode == "AIR" and self.to_node == "DEST_RIYADH")
        self.color_hex = self._pick_color()
        self.progress = (pid % 4) * 0.12
        self.speed_kmh = 750.0 if self.is_transcontinental else MODE_PROPERTIES[self.mode]["speed_kmh"]
        self.assembled = False
        self.is_queued = False
        self.lat = 0.0
        self.lon = 0.0
        self.alt = 8500.0 if self.is_transcontinental else MODE_PROPERTIES[self.mode]["alt"]
        self.heading = 0.0

    def _pick_color(self) -> str:
        if self.dna == "EXPRESS_PLATOON" and self.mode == "ROAD" and self.pid % 2 == 0:
            return "#facc15"
        return MODE_PROPERTIES.get(self.mode, {}).get("color", "#3b82f6")


class OrcadelSimulationBridge:
    def __init__(self):
        self.hubs = HUBS
        self.corridors = CORRIDORS
        self.router = PhysicalInternetRouter(self.hubs)
        self.blocked_edges: Set[str] = set()
        self.vehicles: List[SimPacket] = []
        self.assembled_count = 0
        self.active_alert = None
        self.decision_reason = "DIR+DAC Router: Balancing Urgent Air, E11/E611 Platoons, Etihad Rail & Sea Feeders."
        self.init_vehicles()

    def _get_blocked_nodes(self) -> Set[str]:
        nodes: Set[str] = set()
        if "E11" in self.blocked_edges:
            nodes.add("E11_EXPRESSWAY")
        if "PORT" in self.blocked_edges:
            nodes.add("PORT_KHALIFA")
        return nodes

    def _get_live_edge_loads(self) -> Dict[Tuple[str, str], int]:
        loads: Dict[Tuple[str, str], int] = {}
        for v in self.vehicles:
            if not v.assembled:
                for i in range(v.route_idx, len(v.route) - 1):
                    edge = (v.route[i], v.route[i + 1])
                    loads[edge] = loads.get(edge, 0) + 1
        return loads

    def init_vehicles(self):
        self.assembled_count = 0
        self.vehicles = []
        blocked = self._get_blocked_nodes()
        edge_loads: Dict[Tuple[str, str], int] = {}

        # Mixed manifest: 2 Urgent Air, 14 identical Express Commercial, 4 Bulk Economy.
        # The 14 identical Express Commercial packets naturally split across E11, E611,
        # and Etihad Rail due to live edge_loads capacity pressure!
        dna_assignments = (
            ["URGENT_AIR"] * 2
            + ["EXPRESS_PLATOON"] * 14
            + ["BULK_SEA_RAIL"] * 4
        )

        for pid, dna in enumerate(dna_assignments, start=1):
            path, modes, _ = self.router.compute_optimal_route(
                "PORT_JEBEL_ALI", "DEST_RIYADH", dna, blocked, edge_loads
            )
            if len(path) >= 2:
                for i in range(len(path) - 1):
                    edge = (path[i], path[i + 1])
                    edge_loads[edge] = edge_loads.get(edge, 0) + 1
                self.vehicles.append(SimPacket(pid, dna, path, modes))

    def block_edge(self, edge_key: str, active: bool = True):
        if active:
            self.blocked_edges.add(edge_key)
            blocked_nodes = self._get_blocked_nodes()

            if edge_key == "E11":
                self.active_alert = {
                    "lon": 55.045,
                    "lat": 24.935,
                    "title": "STRAY COMMUTER TRAFFIC ON E11 (+45m DELAY)",
                    "reason": "DIR Router dynamically diverting platoons via E611 & Rail",
                }
                self.decision_reason = (
                    "E11 Congested -> Wardrop Equilibrium shifted excess trucks to E611 & Etihad Rail in 0.06ms."
                )
            elif edge_key == "PORT":
                self.active_alert = {
                    "lon": 54.720,
                    "lat": 24.840,
                    "title": "SEA CHANNEL CONGESTION AT KHALIFA BERTH",
                    "reason": "DIR Router shifting bulk cargo onto Etihad Rail Depot",
                }
                self.decision_reason = (
                    "Sea Channel Locked -> Bulk Economy shifted to direct Etihad Rail in 0.06ms."
                )

            edge_loads = self._get_live_edge_loads()
            for v in self.vehicles:
                if not v.assembled and any(bn in v.route[v.route_idx:] for bn in blocked_nodes):
                    new_path, new_modes, _ = self.router.compute_optimal_route(
                        v.from_node, "DEST_RIYADH", v.dna, blocked_nodes, edge_loads
                    )
                    if len(new_path) >= 2:
                        v.route = new_path
                        v.modes = new_modes
                        v.route_idx = 0
                        v.from_node = v.route[0]
                        v.to_node = v.route[1]
                        v.mode = v.modes[0]
                        v.color_hex = v._pick_color()
                        v.progress = 0.0
                        for i in range(len(new_path) - 1):
                            e = (new_path[i], new_path[i + 1])
                            edge_loads[e] = edge_loads.get(e, 0) + 1
        else:
            self.blocked_edges.discard(edge_key)
            self.active_alert = None
            self.decision_reason = "All corridors clear -> Normal multi-modal DIR+DAC equilibrium restored."

    def step(self, dt: float = 0.033):
        blocked_nodes = self._get_blocked_nodes()

        for v in self.vehicles:
            if v.assembled:
                continue

            if v.to_node in blocked_nodes and v.progress > 0.45:
                v.is_queued = True
                v.speed_kmh = max(0.0, v.speed_kmh - 25.0 * dt)
                continue
            else:
                v.is_queued = False
                v.is_transcontinental = (v.mode == "AIR" and v.to_node == "DEST_RIYADH")
                target_spd = 750.0 if v.is_transcontinental else MODE_PROPERTIES[v.mode]["speed_kmh"]
                v.speed_kmh = min(target_spd, v.speed_kmh + 15.0 * dt)

            step_rate = 0.0014 if v.is_transcontinental else MODE_PROPERTIES[v.mode]["step"]
            v.progress += step_rate

            if v.progress >= 1.0:
                v.progress = 0.0
                v.route_idx += 1
                if v.route_idx >= len(v.route) - 1:
                    v.assembled = True
                    self.assembled_count += 1
                    continue
                v.from_node = v.route[v.route_idx]
                v.to_node = v.route[v.route_idx + 1]
                v.mode = v.modes[min(len(v.modes) - 1, v.route_idx)]
                v.color_hex = v._pick_color()

            n1 = self.hubs[v.from_node]
            n2 = self.hubs[v.to_node]

            v.lat = n1["lat"] + (n2["lat"] - n1["lat"]) * v.progress
            v.lon = n1["lon"] + (n2["lon"] - n1["lon"]) * v.progress

            if v.is_transcontinental:
                climb = math.sin(v.progress * math.pi)
                v.alt = 300.0 + climb * 8200.0
            else:
                v.alt = MODE_PROPERTIES[v.mode]["alt"]

            d_lon = n2["lon"] - n1["lon"]
            d_lat = n2["lat"] - n1["lat"]
            v.heading = (math.degrees(math.atan2(d_lon, d_lat)) + 360) % 360

    def get_telemetry_payload(self) -> Dict[str, Any]:
        vehicle_list = []
        platoon_pairs = []
        road_pts = []

        for v in self.vehicles:
            vehicle_list.append({
                "id": v.pid,
                "dna": v.dna,
                "mode": v.mode,
                "lat": round(v.lat, 6),
                "lon": round(v.lon, 6),
                "alt": round(v.alt, 1),
                "heading": round(v.heading, 1),
                "speed_kmh": round(v.speed_kmh, 1),
                "assembled": v.assembled,
                "is_queued": v.is_queued,
                "is_transcontinental": v.is_transcontinental,
                "color": v.color_hex,
            })
            if v.mode == "ROAD" and not v.assembled:
                road_pts.append((v.lat, v.lon))

        for i in range(len(road_pts) - 1):
            p1, p2 = road_pts[i], road_pts[i + 1]
            if math.hypot(p1[0] - p2[0], p1[1] - p2[1]) < 0.03:
                platoon_pairs.append([p1[1], p1[0], p2[1], p2[0]])

        return {
            "vehicles": vehicle_list,
            "assembled_count": self.assembled_count,
            "blocked_edges": list(self.blocked_edges),
            "platoon_lasers": platoon_pairs,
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