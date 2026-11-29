"""
Orcadel Lean Physical Internet Engine (DIR + DAC Multi-Objective Router).
Consumes COMMERCIAL_HUBS & COMMERCIAL_CORRIDORS from multi_modal_city.py.
"""

import heapq
import time
from typing import Dict, List, Tuple, Set, Any

from .multi_modal_city import COMMERCIAL_HUBS, COMMERCIAL_CORRIDORS, haversine_km

CARGO_DNA = {
    "URGENT_AIR": {
        "label": "Urgent Avionics (Time-Critical)",
        "w_time": 60.0,
        "w_cost": 0.05,
        "w_handoff": 1.0,
        "rail_wait_hrs": 3.0,
    },
    "EXPRESS_PLATOON": {
        "label": "Express Commercial (Speed + Fuel Efficiency)",
        "w_time": 18.0,
        "w_cost": 0.60,
        "w_handoff": 5.0,
        "rail_wait_hrs": 3.0,
    },
    "INTERMODAL_RAIL": {
        "label": "Heavy Industrial (Cost + Carbon Priority)",
        "w_time": 4.0,
        "w_cost": 2.50,
        "w_handoff": 2.0,
        "rail_wait_hrs": 0.5,
    },
    "BULK_SEA_RAIL": {
        "label": "Bulk Commodities (Lowest Cost Per Ton-Mile)",
        "w_time": 0.5,
        "w_cost": 4.00,
        "w_handoff": 1.0,
        "rail_wait_hrs": 0.5,
    },
}


class PhysicalInternetRouter:
    """
    Sub-millisecond CPU Multi-Objective Router solving:
    Score(e) = w_time * (dist / speed + marshalling) + w_cost * $ + w_handoff * Switch + Hazard
    """

    def __init__(self, hubs: Dict[str, Any] = None):
        self.hubs = hubs or COMMERCIAL_HUBS
        self.corridors = COMMERCIAL_CORRIDORS
        self.last_compute_ms = 0.06

    def compute_optimal_route(
        self, start: str, dest: str, dna_type: str, blocked_nodes: Set[str]
    ) -> Tuple[List[str], List[str], float]:
        t0 = time.perf_counter()
        w = CARGO_DNA.get(dna_type, CARGO_DNA["EXPRESS_PLATOON"])

        pq = [(0.0, start, None, [start], [])]
        visited = {}

        while pq:
            cost, curr, prev_mode, path, modes = heapq.heappop(pq)
            if curr == dest:
                self.last_compute_ms = round((time.perf_counter() - t0) * 1000.0, 3)
                return path, modes, round(cost, 2)

            state_key = (curr, prev_mode)
            if state_key in visited and visited[state_key] <= cost:
                continue
            visited[state_key] = cost

            for u, v, mode, spd, cost_km, _co2 in self.corridors:
                if u != curr:
                    continue
                h_u, h_v = self.hubs[u], self.hubs[v]
                seg_km = haversine_km(h_u["lat"], h_u["lon"], h_v["lat"], h_v["lon"])

                time_hrs = seg_km / spd
                if prev_mode != mode and mode == "RAIL":
                    time_hrs += w["rail_wait_hrs"]

                money_usd = seg_km * cost_km
                handoff = 1.0 if (prev_mode is not None and prev_mode != mode) else 0.0
                hazard = 1e6 if (v in blocked_nodes or u in blocked_nodes) else 0.0

                edge_cost = (
                    w["w_time"] * time_hrs
                    + w["w_cost"] * money_usd
                    + w["w_handoff"] * handoff
                    + hazard
                )
                heapq.heappush(pq, (cost + edge_cost, v, mode, path + [v], modes + [mode]))

        self.last_compute_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        return [start, dest], ["AIR"], 999.0