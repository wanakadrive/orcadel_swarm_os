"""
Orcadel Lean Physical Internet Engine: FastAPI + Local Tile Cache + Cesium Telemetry.
"""

import asyncio
import os
import time
import urllib.request
from typing import Dict, Any
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response
from fastapi.middleware.cors import CORSMiddleware

try:
    from orcadel_sumo.sim_bridge import OrcadelSimulationBridge
except ImportError:
    import sys
    sys.path.append(os.path.dirname(__file__))
    from orcadel_sumo.sim_bridge import OrcadelSimulationBridge

app = FastAPI(title="Orcadel Lean Physical Internet Digital Twin", version="15.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

sim = OrcadelSimulationBridge()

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


@app.get("/")
async def get_index():
    return FileResponse(os.path.join(WEB_DIR, "index.html"))


@app.get("/api/tiles/{z}/{x}/{y}.jpg")
async def get_cached_tile(z: int, x: int, y: int):
    tile_path = os.path.join(TILES_DIR, str(z), str(x), f"{y}.jpg")
    if os.path.exists(tile_path) and os.path.getsize(tile_path) > 100:
        return FileResponse(tile_path, media_type="image/jpeg")

    url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Orcadel-Digital-Twin)"})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = resp.read()
            if len(data) > 500:
                os.makedirs(os.path.dirname(tile_path), exist_ok=True)
                with open(tile_path, "wb") as f:
                    f.write(data)
                return Response(content=data, media_type="image/jpeg")
    except Exception:
        pass

    return Response(content=FALLBACK_PNG, media_type="image/png")


@app.post("/api/sim/block_edge")
async def block_edge(payload: Dict[str, Any]):
    edge_key = payload.get("edge_key", "E11")
    active = payload.get("active", True)
    sim.block_edge(edge_key, active)
    return {"status": "EDGE_UPDATED", "edge": edge_key, "active": active}


@app.post("/api/sim/clear_blocks")
async def clear_blocks():
    sim.blocked_edges.clear()
    sim.active_alert = None
    sim.decision_reason = "All corridors clear -> Normal multi-modal DIR+DAC equilibrium restored."
    return {"status": "ALL_BLOCKS_CLEARED"}


@app.post("/api/sim/reset")
async def reset_sim():
    sim.init_vehicles()
    return {"status": "SIMULATION_RESET"}


@app.websocket("/ws/cesium")
async def websocket_cesium(websocket: WebSocket):
    await websocket.accept()
    dt = 0.033

    try:
        while True:
            t0 = time.time()
            sim.step(dt=dt)
            data = sim.get_telemetry_payload()

            await websocket.send_json(data)
            elapsed = time.time() - t0
            await asyncio.sleep(max(0.005, dt - elapsed))

    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"WebSocket Error: {e}")