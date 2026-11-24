"""
Nova Bay 24-Hub Planetary Conurbation & Unified Swarm Packet Engine.
Serves as the physical and topological ground truth for Rovect Swarm OS.
"""

from typing import Dict, List, Tuple, Any, Optional

TransportMode = str  # 'RIVER', 'HIGHWAY', 'RAIL', 'URBAN', 'DRONE'

CITY_NODES: Dict[str, Dict[str, Any]] = {
    "N01_PORT": {"id": "N01_PORT", "name": "DEEPWATER BERTH 4", "type": "PORT", "rx": 0.07, "ry": 0.32, "color": "#06b6d4"},
    "N02_NORTH_PIER": {"id": "N02_NORTH_PIER", "name": "NORTH PIER", "type": "PORT", "rx": 0.12, "ry": 0.17, "color": "#06b6d4"},
    "N03_DRAY": {"id": "N03_DRAY", "name": "COASTAL DRAYAGE", "type": "PORT", "rx": 0.18, "ry": 0.42, "color": "#06b6d4"},
    "N04_RIVER_N": {"id": "N04_RIVER_N", "name": "NORTH RIVER FORK", "type": "WATER", "rx": 0.31, "ry": 0.35, "color": "#06b6d4"},
    "N05_LOCKS": {"id": "N05_LOCKS", "name": "RIVERGATE LOCKS", "type": "WATER", "rx": 0.45, "ry": 0.48, "color": "#06b6d4"},
    "N06_DELTA": {"id": "N06_DELTA", "name": "ESTUARY DELTA", "type": "WATER", "rx": 0.58, "ry": 0.66, "color": "#06b6d4"},
    "N07_HWY_NW": {"id": "N07_HWY_NW", "name": "NW PLATOON GATE", "type": "ROAD", "rx": 0.26, "ry": 0.12, "color": "#3b82f6"},
    "N08_HWY_N": {"id": "N08_HWY_N", "name": "NORTH EXPRESSWAY", "type": "ROAD", "rx": 0.49, "ry": 0.09, "color": "#3b82f6"},
    "N09_HWY_NE": {"id": "N09_HWY_NE", "name": "NE BELTWAY", "type": "ROAD", "rx": 0.72, "ry": 0.13, "color": "#3b82f6"},
    "N10_HWY_E": {"id": "N10_HWY_E", "name": "EAST RING JCT", "type": "ROAD", "rx": 0.92, "ry": 0.46, "color": "#3b82f6"},
    "N11_HWY_SE": {"id": "N11_HWY_SE", "name": "SE INTERCHANGE", "type": "ROAD", "rx": 0.87, "ry": 0.76, "color": "#3b82f6"},
    "N12_HWY_S": {"id": "N12_HWY_S", "name": "SOUTH ORBITAL", "type": "ROAD", "rx": 0.48, "ry": 0.89, "color": "#3b82f6"},
    "N13_HWY_SW": {"id": "N13_HWY_SW", "name": "SW FREIGHT GATE", "type": "ROAD", "rx": 0.14, "ry": 0.78, "color": "#3b82f6"},
    "N14_RAIL_PORT": {"id": "N14_RAIL_PORT", "name": "MARSHALLING YARD", "type": "RAIL", "rx": 0.21, "ry": 0.59, "color": "#f59e0b"},
    "N15_RAIL_CENTRAL": {"id": "N15_RAIL_CENTRAL", "name": "VIADUCT HUB", "type": "RAIL", "rx": 0.40, "ry": 0.69, "color": "#f59e0b"},
    "N16_RAIL_EAST": {"id": "N16_RAIL_EAST", "name": "EAST RAIL DEPOT", "type": "RAIL", "rx": 0.64, "ry": 0.80, "color": "#f59e0b"},
    "N17_URBAN_NW": {"id": "N17_URBAN_NW", "name": "MIDTOWN NORTH", "type": "URBAN", "rx": 0.54, "ry": 0.32, "color": "#10b981"},
    "N18_URBAN_CORE": {"id": "N18_URBAN_CORE", "name": "CYBER-CORE HUB", "type": "URBAN", "rx": 0.61, "ry": 0.48, "color": "#10b981"},
    "N19_URBAN_EAST": {"id": "N19_URBAN_EAST", "name": "TECH GRID PLAZA", "type": "URBAN", "rx": 0.72, "ry": 0.57, "color": "#10b981"},
    "N20_SKY_WEST": {"id": "N20_SKY_WEST", "name": "ISLAND SKYPORT", "type": "AIR", "rx": 0.37, "ry": 0.21, "color": "#a855f7"},
    "N21_SKY_METRO": {"id": "N21_SKY_METRO", "name": "METRO SKYPAD", "type": "AIR", "rx": 0.85, "ry": 0.27, "color": "#a855f7"},
    "N22_URBAN_SOUTH": {"id": "N22_URBAN_SOUTH", "name": "SOUTH GRID DOCK", "type": "URBAN", "rx": 0.53, "ry": 0.60, "color": "#10b981"},
    "DEST_FAB": {"id": "DEST_FAB", "name": "HYPER-FAB", "type": "DESTINATION", "rx": 0.82, "ry": 0.46, "color": "#10b981"},
    "DEST_BIO": {"id": "DEST_BIO", "name": "BIO-PARK", "type": "DESTINATION", "rx": 0.76, "ry": 0.70, "color": "#10b981"},
}

RAW_CORRIDORS: List[Tuple[str, str, TransportMode, float, float]] = [
    ("N01_PORT", "N02_NORTH_PIER", "RIVER", 9.0, 45.0),
    ("N01_PORT", "N03_DRAY", "RIVER", 8.0, 60.0),
    ("N01_PORT", "N14_RAIL_PORT", "RAIL", 10.0, 55.0),
    ("N01_PORT", "N13_HWY_SW", "HIGHWAY", 13.0, 50.0),
    ("N01_PORT", "N20_SKY_WEST", "DRONE", 16.0, 30.0),
    ("N02_NORTH_PIER", "N07_HWY_NW", "HIGHWAY", 9.0, 50.0),
    ("N02_NORTH_PIER", "N04_RIVER_N", "RIVER", 12.0, 45.0),
    ("N03_DRAY", "N04_RIVER_N", "RIVER", 10.0, 55.0),
    ("N03_DRAY", "N07_HWY_NW", "HIGHWAY", 12.0, 45.0),
    ("N03_DRAY", "N14_RAIL_PORT", "RAIL", 9.0, 50.0),
    ("N04_RIVER_N", "N05_LOCKS", "RIVER", 11.0, 50.0),
    ("N04_RIVER_N", "N17_URBAN_NW", "URBAN", 12.0, 40.0),
    ("N05_LOCKS", "N06_DELTA", "RIVER", 12.0, 45.0),
    ("N05_LOCKS", "N18_URBAN_CORE", "URBAN", 10.0, 45.0),
    ("N05_LOCKS", "N15_RAIL_CENTRAL", "RAIL", 11.0, 45.0),
    ("N05_LOCKS", "N22_URBAN_SOUTH", "URBAN", 10.0, 40.0),
    ("N06_DELTA", "DEST_BIO", "RIVER", 11.0, 50.0),
    ("N06_DELTA", "N16_RAIL_EAST", "RAIL", 9.0, 45.0),
    ("N07_HWY_NW", "N08_HWY_N", "HIGHWAY", 12.0, 55.0),
    ("N07_HWY_NW", "N20_SKY_WEST", "DRONE", 9.0, 30.0),
    ("N08_HWY_N", "N09_HWY_NE", "HIGHWAY", 12.0, 55.0),
    ("N08_HWY_N", "N17_URBAN_NW", "HIGHWAY", 11.0, 40.0),
    ("N09_HWY_NE", "N21_SKY_METRO", "HIGHWAY", 9.0, 50.0),
    ("N09_HWY_NE", "N10_HWY_E", "HIGHWAY", 14.0, 50.0),
    ("N09_HWY_NE", "N17_URBAN_NW", "URBAN", 13.0, 35.0),
    ("N10_HWY_E", "DEST_FAB", "HIGHWAY", 8.0, 60.0),
    ("N10_HWY_E", "N11_HWY_SE", "HIGHWAY", 13.0, 45.0),
    ("N11_HWY_SE", "DEST_BIO", "HIGHWAY", 9.0, 55.0),
    ("N11_HWY_SE", "N12_HWY_S", "HIGHWAY", 15.0, 50.0),
    ("N12_HWY_S", "N13_HWY_SW", "HIGHWAY", 15.0, 50.0),
    ("N12_HWY_S", "N15_RAIL_CENTRAL", "HIGHWAY", 11.0, 40.0),
    ("N12_HWY_S", "N16_RAIL_EAST", "HIGHWAY", 11.0, 40.0),
    ("N13_HWY_SW", "N14_RAIL_PORT", "HIGHWAY", 9.0, 45.0),
    ("N14_RAIL_PORT", "N15_RAIL_CENTRAL", "RAIL", 11.0, 60.0),
    ("N15_RAIL_CENTRAL", "N16_RAIL_EAST", "RAIL", 12.0, 60.0),
    ("N15_RAIL_CENTRAL", "N22_URBAN_SOUTH", "RAIL", 9.0, 45.0),
    ("N16_RAIL_EAST", "DEST_BIO", "RAIL", 9.0, 60.0),
    ("N17_URBAN_NW", "N18_URBAN_CORE", "URBAN", 9.0, 45.0),
    ("N17_URBAN_NW", "N21_SKY_METRO", "DRONE", 13.0, 35.0),
    ("N18_URBAN_CORE", "N19_URBAN_EAST", "URBAN", 8.0, 50.0),
    ("N18_URBAN_CORE", "DEST_FAB", "URBAN", 10.0, 50.0),
    ("N19_URBAN_EAST", "DEST_FAB", "URBAN", 7.0, 55.0),
    ("N19_URBAN_EAST", "DEST_BIO", "URBAN", 8.0, 55.0),
    ("N22_URBAN_SOUTH", "N19_URBAN_EAST", "URBAN", 9.0, 45.0),
    ("N22_URBAN_SOUTH", "DEST_BIO", "URBAN", 10.0, 40.0),
    ("N20_SKY_WEST", "N21_SKY_METRO", "DRONE", 17.0, 35.0),
    ("N21_SKY_METRO", "DEST_FAB", "DRONE", 8.0, 50.0),
    ("DEST_BIO", "DEST_FAB", "URBAN", 9.0, 55.0),
]


class Corridor:
    def __init__(self, cid: int, u: str, v: str, mode: TransportMode, base_cost: float, capacity: float):
        self.cid = cid
        self.u = u
        self.v = v
        self.mode = mode
        self.base_cost = base_cost
        self.capacity = capacity
        self.current_load = 0
        self.is_blocked = False


class SwarmPacket:
    def __init__(self, pid: int, start_node: str, next_node: str, cid: int, mode: TransportMode, delay: int):
        self.pid = pid
        self.from_node = start_node
        self.to_node = next_node
        self.corridor_id = cid
        self.mode = mode
        self.progress = 0.0
        self.release_delay = delay
        self.assembled = False
        self.speed_jitter = 0.85 + (pid % 7) * 0.05


class ConurbationSwarmEngine:
    """Manages the full lifecycle of up to 2,500 simultaneous physical packets."""

    def __init__(self):
        self.nodes = CITY_NODES
        self.corridors: List[Corridor] = [
            Corridor(i, u, v, m, c, cap)
            for i, (u, v, m, c, cap) in enumerate(RAW_CORRIDORS)
        ]
        self.packets: List[SwarmPacket] = []
        self.active_destination = "DEST_FAB"
        self.continuous_mode = True
        self.assembled_count = 0
        self.origins = ["N01_PORT", "N02_NORTH_PIER", "N03_DRAY"]
        self.transshipment_events: List[Dict[str, Any]] = []

    def configure_swarm(self, n_packets: int, dest_id: str, continuous: bool):
        self.active_destination = dest_id
        self.continuous_mode = continuous
        self.assembled_count = 0
        self.packets = []

        for i in range(1, n_packets + 1):
            start = self.origins[i % len(self.origins)]
            # Initial default hop
            self.packets.append(
                SwarmPacket(
                    pid=i,
                    start_node=start,
                    next_node="N04_RIVER_N",
                    cid=7,
                    mode="RIVER",
                    delay=int((i / n_packets) * 220),
                )
            )

    def set_corridor_obstacle(self, corridor_ids: List[int], active: bool):
        for cid in corridor_ids:
            if 0 <= cid < len(self.corridors):
                self.corridors[cid].is_blocked = active

    def get_corridor_densities(self) -> List[int]:
        loads = [0] * len(self.corridors)
        for p in self.packets:
            if not p.assembled and p.release_delay <= 0:
                loads[p.corridor_id] += 1
        return loads