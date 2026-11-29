#!/usr/bin/env python3
"""
Pre-downloads global overview (Zoom 0-3) and GCC Commercial Corridor (Zoom 4-8)
Esri World Satellite Imagery tiles into web/tiles/ so Cesium renders 100% reliably offline.
"""

import os
import math
import urllib.request
from concurrent.futures import ThreadPoolExecutor

TILES_DIR = os.path.join(os.path.dirname(__file__), "web", "tiles")


def deg2num(lat_deg: float, lon_deg: float, zoom: int) -> tuple:
    lat_rad = math.radians(lat_deg)
    n = 2.0 ** zoom
    xtile = int((lon_deg + 180.0) / 360.0 * n)
    ytile = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    return (xtile, ytile)


def fetch_tile(args):
    z, x, y = args
    out_dir = os.path.join(TILES_DIR, str(z), str(x))
    out_path = os.path.join(out_dir, f"{y}.jpg")

    if os.path.exists(out_path) and os.path.getsize(out_path) > 500:
        return True

    os.makedirs(out_dir, exist_ok=True)
    # Esri World Imagery uses {z}/{y}/{x} order
    url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Orcadel-Digital-Twin)"})

    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = resp.read()
            if len(data) > 500:
                with open(out_path, "wb") as f:
                    f.write(data)
                return True
    except Exception:
        pass
    return False


def main():
    tiles = []
    # 1. Whole Earth Overview (Zoom 0 to 3: 85 tiles)
    for z in range(0, 4):
        n = 2 ** z
        for x in range(n):
            for y in range(n):
                tiles.append((z, x, y))

    # 2. UAE & Saudi Arabia Corridor (Zoom 4 to 8: ~52 tiles)
    for z in range(4, 9):
        x_min, y_max = deg2num(22.0, 45.0, z)
        x_max, y_min = deg2num(26.5, 56.5, z)
        for x in range(x_min, x_max + 1):
            for y in range(y_min, y_max + 1):
                tiles.append((z, x, y))

    print(f"[TILES] Downloading {len(tiles)} satellite map tiles to {TILES_DIR}...")
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(fetch_tile, tiles))

    ok_count = sum(1 for r in results if r)
    print(f"[TILES] Cached {ok_count}/{len(tiles)} satellite tiles locally!")


if __name__ == "__main__":
    main()