"""
Nova Bay 24-Hub Planetary Conurbation & High-Scale Packet Swarm Engine.
Couples Elastic H-MFlow edge backpressure with GFlowNet DAG forward sampling
for 500 to 2,500+ simultaneous physical packets.
"""

import math
import heapq
import random
from typing import Dict, List, Tuple, Any


class NovaBayCityGraph:
    def __init__(self):
        self.nodes: Dict[str, Dict[str, Any]] = {
            "N01_PORT": {"name": "DEEPWATER BERTH 4", "rx": 0.07, "ry": 0.30},
            "N02_NORTH_PIER": {"name": "NORTH CONTAINER PIER", "rx": 0.12, "ry": 0.16},
            "N03_DRAY": {"name": "COASTAL DRAYAGE YARD", "rx": 0.17, "ry": 0.40},
            "N04_RIVER_N": {"name": "NORTH RIVER FORK", "rx": 0.30, "ry": 0.34},
            "N05_LOCKS": {"name": "RIVERGATE CENTRAL LOCKS", "rx": 0.44, "ry": 0.48},
            "N06_DELTA": {"name": "SOUTH ESTUARY DELTA", "rx": 0.58, "ry": 0.66},
            "N07_HWY_NW": {"name": "NW PLATOON INTERCHANGE", "rx": 0.25, "ry": 0.12},
            "N08_HWY_N": {"name": "NORTH RING EXPRESSWAY", "rx": 0.48, "ry": 0.09},
            "N09_HWY_NE": {"name": "NE BELTWAY GATEWAY", "rx": 0.72, "ry": 0.13},
            "N10_HWY_E": {"name": "EAST CORRIDOR JUNCTION", "rx": 0.91, "ry": 0.46},
            "N11_HWY_SE": {"name": "SE RING INTERCHANGE", "rx": 0.86, "ry": 0.76},
            "N12_HWY_S": {"name": "SOUTH ORBITAL HIGHWAY", "rx": 0.48, "ry": 0.90},
            "N13_HWY_SW": {"name": "SW FREIGHT GATEWAY", "rx": 0.14, "ry": 0.78},
            "N14_RAIL_PORT": {"name": "PORT RAIL MARSHALLING", "rx": 0.20, "ry": 0.58},
            "N15_RAIL_CENTRAL": {"name": "CENTRAL VIADUCT HUB", "rx": 0.40, "ry": 0.68},
            "N16_RAIL_EAST": {"name": "EAST RAIL FREIGHT DEPOT", "rx": 0.64, "ry": 0.80},
            "N17_URBAN_NW": {"name": "MIDTOWN NORTH CROSSING", "rx": 0.54, "ry": 0.32},
            "N18_URBAN_CORE": {"name": "CYBER-CORE TRANSIT HUB", "rx": 0.60, "ry": 0.48},
            "N19_URBAN_EAST": {"name": "EAST TECH GRID PLAZA", "rx": 0.72, "ry": 0.56},
            "N20_SKY_WEST": {"name": "AERO ISLAND SKYPORT", "rx": 0.36, "ry": 0.20},
            "N21_SKY_METRO": {"name": "METRO HIGH-ALTITUDE PAD", "rx": 0.84, "ry": 0.26},
            "N22_URBAN_SOUTH": {"name": "SOUTH DISTRICT DOCK", "rx": 0.54, "ry": 0.60},
            "DEST_FAB": {"name": "CYBER-DISTRICT HYPER-FAB", "rx": 0.82, "ry": 0.46},
            "DEST_BIO": {"name": "REGIONAL BIO-MEDICAL PARK", "rx": 0.76, "ry": 0.70},
        }

        self.corridors: List[Tuple[str, str, str, float, float]] = [
            # (node_a, node_b, mode, base_cost, capacity)
            ("N01_PORT", "N02_NORTH_PIER", "RIVER", 9.0, 45.0),
            ("N01_PORT", "N03_DRAY", "RIVER", 8.0, 55.0),
            ("N01_PORT", "N14_RAIL_PORT", "RAIL", 11.0, 50.0),
            ("N01_PORT", "N13_HWY_SW", "HIGHWAY", 14.0, 45.0),
            ("N01_PORT", "N20_SKY_WEST", "DRONE", 18.0, 25.0),
            ("N02_NORTH_PIER", "N07_HWY_NW", "HIGHWAY", 10.0, 45.0),
            ("N02_NORTH_PIER", "N04_RIVER_N", "RIVER", 13.0, 40.0),
            ("N03_DRAY", "N04_RIVER_N", "RIVER", 11.0, 50.0),
            ("N03_DRAY", "N07_HWY_NW", "HIGHWAY", 13.0, 40.0),
            ("N03_DRAY", "N14_RAIL_PORT", "RAIL", 9.0, 45.0),
            ("N04_RIVER_N", "N05_LOCKS", "RIVER", 12.0, 45.0),
            ("N04_RIVER_N", "N17_URBAN_NW", "URBAN", 13.0, 35.0),
            ("N05_LOCKS", "N06_DELTA", "RIVER", 13.0, 45.0),
            ("N05_LOCKS", "N18_URBAN_CORE", "URBAN", 10.0, 40.0),
            ("N05_LOCKS", "N15_RAIL_CENTRAL", "RAIL", 12.0, 40.0),
            ("N05_LOCKS", "N22_URBAN_SOUTH", "URBAN", 10.0, 35.0),
            ("N06_DELTA", "DEST_BIO", "RIVER", 12.0, 45.0),
            ("N06_DELTA", "N16_RAIL_EAST", "RAIL", 10.0, 40.0),
            ("N07_HWY_NW", "N08_HWY_N", "HIGHWAY", 13.0, 50.0),
            ("N07_HWY_NW", "N20_SKY_WEST", "DRONE", 9.0, 30.0),
            ("N08_HWY_N", "N09_HWY_NE", "HIGHWAY", 13.0, 50.0),
            ("N08_HWY_N", "N17_URBAN_NW", "HIGHWAY", 12.0, 40.0),
            ("N09_HWY_NE", "N21_SKY_METRO", "HIGHWAY", 9.0, 45.0),
            ("N09_HWY_NE", "N10_HWY_E", "HIGHWAY", 16.0, 45.0),
            ("N09_HWY_NE", "N17_URBAN_NW", "URBAN", 13.0, 35.0),
            ("N10_HWY_E", "DEST_FAB", "HIGHWAY", 8.0, 55.0),
            ("N10_HWY_E", "N11_HWY_SE", "HIGHWAY", 14.0, 45.0),
            ("N11_HWY_SE", "DEST_BIO", "HIGHWAY", 9.0, 50.0),
            ("N11_HWY_SE", "N12_HWY_S", "HIGHWAY", 16.0, 45.0),
            ("N12_HWY_S", "N13_HWY_SW", "HIGHWAY", 16.0, 45.0),
            ("N12_HWY_S", "N15_RAIL_CENTRAL", "HIGHWAY", 12.0, 40.0),
            ("N12_HWY_S", "N16_RAIL_EAST", "HIGHWAY", 11.0, 40.0),
            ("N13_HWY_SW", "N14_RAIL_PORT", "HIGHWAY", 10.0, 40.0),
            ("N14_RAIL_PORT", "N15_RAIL_CENTRAL", "RAIL", 12.0, 55.0),
            ("N15_RAIL_CENTRAL", "N16_RAIL_EAST", "RAIL", 13.0, 55.0),
            ("N15_RAIL_CENTRAL", "N22_URBAN_SOUTH", "RAIL", 9.0, 40.0),
            ("N16_RAIL_EAST", "DEST_BIO", "RAIL", 9.0, 55.0),
            ("N17_URBAN_NW", "N18_URBAN_CORE", "URBAN", 9.0, 40.0),
            ("N17_URBAN_NW", "N21_SKY_METRO", "DRONE", 14.0, 30.0),
            ("N18_URBAN_CORE", "N19_URBAN_EAST", "URBAN", 9.0, 45.0),
            ("N18_URBAN_CORE", "DEST_FAB", "URBAN", 11.0, 45.0),
            ("N19_URBAN_EAST", "DEST_FAB", "URBAN", 7.0, 55.0),
            ("N19_URBAN_EAST", "DEST_BIO", "URBAN", 8.0, 50.0),
            ("N22_URBAN_SOUTH", "N19_URBAN_EAST", "URBAN", 10.0, 40.0),
            ("N22_URBAN_SOUTH", "DEST_BIO", "URBAN", 11.0, 40.0),
            ("N20_SKY_WEST", "N21_SKY_METRO", "DRONE", 20.0, 30.0),
            ("N21_SKY_METRO", "DEST_FAB", "DRONE", 8.0, 45.0),
            ("DEST_BIO", "DEST_FAB", "URBAN", 10.0, 50.0),
        ]

    def solve_potentials(self, dest_id: str, edge_loads: Dict[Tuple[str, str], int], blocked_pairs: set) -> Dict[str, float]:
        """Solves discrete Eikonal / Bellman node potentials Phi(u) with congestion elasticity."""
        adj: Dict[str, List[Tuple[str, float]]] = {nid: [] for nid in self.nodes}
        for u, v, _, base_cost, cap in self.corridors:
            load = edge_loads.get((u, v), 0) + edge_loads.get((v, u), 0)
            congestion_factor = 1.0 + 0.35 * ((load / max(1.0, cap)) ** 1.6)
            penalty = 8000.0 if ((u, v) in blocked_pairs or (v, u) in blocked_pairs) else 0.0
            eff_cost = base_cost * congestion_factor + penalty
            adj[u].append((v, eff_cost))
            adj[v].append((u, eff_cost))

        phi = {nid: float("inf") for nid in self.nodes}
        phi[dest_id] = 0.0
        pq = [(0.0, dest_id)]

        while pq:
            d, curr = heapq.heappop(pq)
            if d > phi[curr]:
                continue
            for nxt, w in adj[curr]:
                if d + w < phi[nxt]:
                    phi[nxt] = d + w
                    heapq.heappush(pq, (phi[nxt], nxt))
        return phi