"""
Multi-Resolution H3 Spatial Engine & Pure-Python Geometric Fallback.
Provides hierarchical spatial indexing across Level-of-Detail (LOD) resolutions:
- Res 6  (~36 km): Macroeconomic continental flow corridors
- Res 8  (~460 m): Highway platooning segments
- Res 10 (~15 m) : Urban micro-markets & fluid intersections
- Res 12 (~0.3 m): Kinetic transshipment hardpoint docking envelope
"""

import math
from typing import List, Tuple, Dict, Any, Optional

try:
    import h3
    H3_AVAILABLE = True
except ImportError:
    H3_AVAILABLE = False


class HexCell:
    def __init__(self, cell_id: str, resolution: int, lat: float, lon: float, boundary: List[List[float]]):
        self.cell_id = cell_id
        self.resolution = resolution
        self.lat = lat
        self.lon = lon
        self.boundary = boundary  # List of [lon, lat] pairs for Deck.gl PolygonLayer

    def to_dict(self) -> Dict[str, Any]:
        return {
            "cell_id": self.cell_id,
            "resolution": self.resolution,
            "lat": self.lat,
            "lon": self.lon,
            "boundary": self.boundary,
        }


class H3SpatialEngine:
    """
    Robust multi-resolution spatial engine.
    Uses the native Uber H3 C-binding library if installed; otherwise falls back
    to an exact geometric axial/cube hexagonal projection system.
    """

    # Resolution edge lengths in meters
    RES_EDGE_METERS = {
        6: 36000.0,
        8: 461.0,
        10: 15.0,
        12: 0.35,
    }

    # Resolution edge lengths in approximate latitude degrees
    RES_DEGREE_RADIUS = {
        6: 0.324,
        8: 0.00414,
        10: 0.000135,
        12: 0.00000315,
    }

    def __init__(self, ref_lat: float = 9.9674, ref_lon: float = 76.2624):
        """
        Anchor coordinates default to Port of Kochi / NH-66 Logistics Corridor
        (9.9674 N, 76.2624 E), a prime multi-modal maritime/highway testbed.
        """
        self.ref_lat = ref_lat
        self.ref_lon = ref_lon
        self.h3_active = H3_AVAILABLE

    def lat_lon_to_cell(self, lat: float, lon: float, resolution: int = 8) -> str:
        if self.h3_active:
            try:
                # Support both h3 v3 and v4 APIs
                if hasattr(h3, "latlng_to_cell"):
                    return h3.latlng_to_cell(lat, lon, resolution)
                return h3.geo_to_h3(lat, lon, resolution)
            except Exception:
                pass
        return self._geometric_lat_lon_to_id(lat, lon, resolution)

    def cell_to_boundary(self, cell_id: str) -> List[List[float]]:
        """Returns polygon boundary as [[lon, lat], [lon, lat], ...] for Deck.gl."""
        if self.h3_active and not cell_id.startswith("geo_"):
            try:
                if hasattr(h3, "cell_to_boundary"):
                    coords = h3.cell_to_boundary(cell_id)
                else:
                    coords = h3.h3_to_geo_boundary(cell_id)
                # Deck.gl expects [lon, lat]
                return [[pt[1], pt[0]] for pt in coords]
            except Exception:
                pass
        return self._geometric_id_to_boundary(cell_id)

    def cell_to_lat_lon(self, cell_id: str) -> Tuple[float, float]:
        if self.h3_active and not cell_id.startswith("geo_"):
            try:
                if hasattr(h3, "cell_to_latlng"):
                    return h3.cell_to_latlng(cell_id)
                return h3.h3_to_geo(cell_id)
            except Exception:
                pass
        return self._geometric_id_to_center(cell_id)

    def get_neighbors(self, cell_id: str) -> List[str]:
        if self.h3_active and not cell_id.startswith("geo_"):
            try:
                if hasattr(h3, "grid_disk"):
                    disk = h3.grid_disk(cell_id, 1)
                else:
                    disk = h3.k_ring(cell_id, 1)
                return [c for c in disk if c != cell_id]
            except Exception:
                pass
        return self._geometric_neighbors(cell_id)

    # -------------------------------------------------------------------------
    # Pure-Python Axial / Cube Geometric Fallback Implementation
    # -------------------------------------------------------------------------

    def _geometric_lat_lon_to_id(self, lat: float, lon: float, res: int) -> str:
        edge_m = self.RES_EDGE_METERS.get(res, 461.0)
        r_earth = 6378137.0
        x = r_earth * math.radians(lon - self.ref_lon) * math.cos(math.radians(self.ref_lat))
        y = r_earth * math.radians(lat - self.ref_lat)

        # Pointy-topped hexagonal coordinate conversion
        q = (math.sqrt(3.0) / 3.0 * x - 1.0 / 3.0 * y) / edge_m
        r = (2.0 / 3.0 * y) / edge_m

        # Cube coordinate rounding to nearest hex
        rx, ry, rz = self._cube_round(q, -q - r, r)
        return f"geo_r{res}_{rx:+07d}_{rz:+07d}"

    def _parse_geometric_id(self, cell_id: str) -> Tuple[int, int, int]:
        parts = cell_id.split("_")
        if len(parts) >= 4 and parts[0] == "geo":
            res = int(parts[1][1:])
            q = int(parts[2])
            r = int(parts[3])
            return res, q, r
        return 8, 0, 0

    def _geometric_id_to_center(self, cell_id: str) -> Tuple[float, float]:
        res, q, r = self._parse_geometric_id(cell_id)
        edge_m = self.RES_EDGE_METERS.get(res, 461.0)
        x = edge_m * (math.sqrt(3.0) * q + math.sqrt(3.0) / 2.0 * r)
        y = edge_m * (3.0 / 2.0 * r)

        r_earth = 6378137.0
        lat = self.ref_lat + math.degrees(y / r_earth)
        lon = self.ref_lon + math.degrees(x / (r_earth * math.cos(math.radians(self.ref_lat))))
        return lat, lon

    def _geometric_id_to_boundary(self, cell_id: str) -> List[List[float]]:
        lat, lon = self._geometric_id_to_center(cell_id)
        res, _, _ = self._parse_geometric_id(cell_id)
        deg_radius = self.RES_DEGREE_RADIUS.get(res, 0.00414)

        verts: List[List[float]] = []
        for i in range(6):
            angle = math.radians(60.0 * i + 30.0)
            v_lat = lat + deg_radius * math.sin(angle)
            v_lon = lon + (deg_radius / math.cos(math.radians(max(0.0001, abs(lat))))) * math.cos(angle)
            verts.append([round(v_lon, 7), round(v_lat, 7)])
        return verts

    def _geometric_neighbors(self, cell_id: str) -> List[str]:
        res, q, r = self._parse_geometric_id(cell_id)
        axial_directions = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]
        neighbors = []
        for dq, dr in axial_directions:
            neighbors.append(f"geo_r{res}_{q + dq:+07d}_{r + dr:+07d}")
        return neighbors

    def _cube_round(self, frac_x: float, frac_y: float, frac_z: float) -> Tuple[int, int, int]:
        rx = round(frac_x)
        ry = round(frac_y)
        rz = round(frac_z)
        dx = abs(rx - frac_x)
        dy = abs(ry - frac_y)
        dz = abs(rz - frac_z)
        if dx > dy and dx > dz:
            rx = -ry - rz
        elif dy > dz:
            ry = -rx - rz
        else:
            rz = -rx - ry
        return rx, ry, rz

    def generate_corridor_cells(
        self, start_lat: float, start_lon: float, end_lat: float, end_lon: float, resolution: int = 8
    ) -> List[HexCell]:
        """Generates an initial corridor of hexagonal cells between two geographic points."""
        cells: Dict[str, HexCell] = {}
        steps = max(10, int(math.hypot(end_lat - start_lat, end_lon - start_lon) / self.RES_DEGREE_RADIUS.get(resolution, 0.004)))
        for s in range(steps + 1):
            alpha = s / float(steps)
            lat = start_lat + alpha * (end_lat - start_lat)
            lon = start_lon + alpha * (end_lon - start_lon)
            cid = self.lat_lon_to_cell(lat, lon, resolution)
            if cid not in cells:
                c_lat, c_lon = self.cell_to_lat_lon(cid)
                poly = self.cell_to_boundary(cid)
                cells[cid] = HexCell(cid, resolution, c_lat, c_lon, poly)
            # Add immediate neighbors to give width to the flow tube
            for n_id in self.get_neighbors(cid):
                if n_id not in cells:
                    n_lat, n_lon = self.cell_to_lat_lon(n_id)
                    n_poly = self.cell_to_boundary(n_id)
                    cells[n_id] = HexCell(n_id, resolution, n_lat, n_lon, n_poly)
        return list(cells.values())