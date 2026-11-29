"""
Orcadel SUMO Network Exporter: Consumes COMMERCIAL_HUBS & COMMERCIAL_CORRIDORS
directly from orcadel_core.multi_modal_city as the single source of truth.
"""

import math
import os
import xml.etree.ElementTree as ET
from orcadel_core.multi_modal_city import COMMERCIAL_HUBS as HUBS, COMMERCIAL_CORRIDORS

# Re-export 4-tuple corridors for SUMO compatibility: (u, v, mode, speed_kmh)
CORRIDORS = [(u, v, mode, spd) for u, v, mode, spd, _, _ in COMMERCIAL_CORRIDORS]


def build_sumo_network_files(output_dir: str):
    os.makedirs(output_dir, exist_ok=True)
    nod_file = os.path.join(output_dir, "orcadel.nod.xml")
    edg_file = os.path.join(output_dir, "orcadel.edg.xml")

    nodes_root = ET.Element("nodes")
    for k, h in HUBS.items():
        x_m = (h["lon"] - 51.5) * 111000.0 * math.cos(math.radians(24.5))
        y_m = (h["lat"] - 24.5) * 111000.0
        ET.SubElement(nodes_root, "node", {"id": k, "x": f"{x_m:.2f}", "y": f"{y_m:.2f}", "type": "priority"})
    ET.ElementTree(nodes_root).write(nod_file, encoding="utf-8", xml_declaration=True)

    edges_root = ET.Element("edges")
    for u, v, mode, spd in CORRIDORS:
        speed_ms = spd / 3.6
        num_lanes = "2" if mode == "ROAD" else "1"
        ET.SubElement(edges_root, "edge", {"id": f"E_{u}_{v}", "from": u, "to": v, "priority": "3", "numLanes": num_lanes, "speed": f"{speed_ms:.2f}"})
        ET.SubElement(edges_root, "edge", {"id": f"E_{v}_{u}", "from": v, "to": u, "priority": "3", "numLanes": num_lanes, "speed": f"{speed_ms:.2f}"})
    ET.ElementTree(edges_root).write(edg_file, encoding="utf-8", xml_declaration=True)

    print(f"[SUMO NETWORK] Compiled {len(HUBS)} hubs and {len(CORRIDORS)} corridors from Single Source of Truth.")
    return nod_file, edg_file