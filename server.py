"""
Orcadel Lean Physical Internet Engine: FastAPI + Local Tile Cache + Cesium Telemetry.
"""

import asyncio
from contextlib import asynccontextmanager
import os
import time
import urllib.request
from typing import Dict, Any, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response
from fastapi.middleware.cors import CORSMiddleware

try:
    from orcadel_sumo.sim_bridge import OrcadelSimulationBridge
    from orcadel_core.multi_modal_city import CommercialCorridorGraph
except ImportError:
    import sys
    sys.path.append(os.path.dirname(__file__))
    from orcadel_sumo.sim_bridge import OrcadelSimulationBridge
    from orcadel_core.multi_modal_city import CommercialCorridorGraph

sim = OrcadelSimulationBridge()
corridor_graph = CommercialCorridorGraph()


async def _sim_loop():
    dt = 0.033
    while True:
        t0 = time.perf_counter()
        sim.step(dt=dt)
        elapsed = time.perf_counter() - t0
        await asyncio.sleep(max(0.005, dt - elapsed))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    task = asyncio.create_task(_sim_loop())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Orcadel Lean Physical Internet Digital Twin",
    version="15.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(BASE_DIR, "web")
TILES_DIR = os.path.join(WEB_DIR, "tiles")
os.makedirs(TILES_DIR, exist_ok=True)

if os.path.exists(WEB_DIR):
    app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

FALLBACK_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc`\x00\x00"
    b"\x00\x02\x00\x01H\xaf\xa4q\x00\x00\x00\x00IEND\xaeB`\x82"
)


def _fetch_and_cache_tile(z: int, x: int, y: int, tile_path: str) -> Optional[bytes]:
    url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Orcadel-Digital-Twin)"})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = resp.read()
            if len(data) > 500:
                os.makedirs(os.path.dirname(tile_path), exist_ok=True)
                with open(tile_path, "wb") as f:
                    f.write(data)
                return data
    except Exception:
        pass
    return None


@app.get("/")
async def get_index():
    return FileResponse(os.path.join(WEB_DIR, "index.html"))


@app.get("/api/tiles/{z}/{x}/{y}.jpg")
async def get_cached_tile(z: int, x: int, y: int):
    tile_path = os.path.join(TILES_DIR, str(z), str(x), f"{y}.jpg")
    if os.path.exists(tile_path) and os.path.getsize(tile_path) > 100:
        return FileResponse(tile_path, media_type="image/jpeg")

    data = await asyncio.to_thread(_fetch_and_cache_tile, z, x, y, tile_path)
    if data:
        return Response(content=data, media_type="image/jpeg")

    return Response(content=FALLBACK_PNG, media_type="image/png")


@app.get("/api/sim/benchmark")
async def get_benchmark():
    return {
        "reference_20t": corridor_graph.get_legacy_vs_orcadel_benchmark(20.0),
        "live_manifest": {
            "manifest": sim.active_manifest_key,
            "fill_rate_pct": sim.fill_rate_pct,
            "units": len(sim.vehicles),
            **sim.manifest_metrics,
        },
    }


@app.post("/api/sim/block_edge")
async def block_edge(payload: Dict[str, Any]):
    edge_key = payload.get("edge_key", "E11")
    active = payload.get("active", True)
    sim.block_edge(edge_key, active)
    return {"status": "EDGE_UPDATED", "edge": edge_key, "active": active}


@app.post("/api/sim/clear_blocks")
async def clear_blocks():
    sim.clear_blocks()
    return {"status": "ALL_BLOCKS_CLEARED"}


@app.post("/api/sim/reset")
async def reset_sim():
    sim.init_vehicles()
    return {"status": "SIMULATION_RESET"}


@app.post("/api/sim/manifest")
async def set_manifest(payload: Dict[str, Any]):
    key = payload.get("manifest", "MIXED")
    sim.init_vehicles(manifest_key=key)
    return {"status": "MANIFEST_UPDATED", "manifest": key, "total_units": len(sim.vehicles)}


@app.websocket("/ws/cesium")
async def websocket_cesium(websocket: WebSocket):
    await websocket.accept()
    dt = 0.033

    try:
        while True:
            t0 = time.perf_counter()
            data = sim.get_telemetry_payload()
            await websocket.send_json(data)
            elapsed = time.perf_counter() - t0
            await asyncio.sleep(max(0.01, dt - elapsed))

    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"WebSocket Error: {e}")
