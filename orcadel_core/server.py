"""
Oracadel Swarm OS: High-Scale Multi-Modal Telemetry Server (500 to 2,500+ Packets).
Streams Elastic H-MFlow PDE stability, GFlowNet mode entropy, LNN/CBF physics,
and 1.5% M2M Merkle DAG clearinghouse telemetry at 60 Hz.
"""

import asyncio
import time
import math
from typing import Dict, Any
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .multi_modal_city import NovaBayCityGraph
from .oracle_hmflow import ElasticHMFlowOracle, GFlowNetTrajectoryBalance
from .liquid_platooning import PlatoonController, KineticTransshipmentEKF
from .swarm_clearinghouse import SwarmClearinghouse, MerkleDAGLedger

app = FastAPI(title="Orcadel Swarm OS High-Scale Conurbation Server", version="5.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

city_graph = NovaBayCityGraph()
oracle = ElasticHMFlowOracle(grid_res=40)
gflownet = GFlowNetTrajectoryBalance(oracle)
platoon = PlatoonController()
ekf = KineticTransshipmentEKF()
ledger = MerkleDAGLedger()
clearinghouse = SwarmClearinghouse(ledger)


@app.get("/api/state")
async def get_state():
    return {
        "status": "RUNNING_24_HUB_HIGH_SCALE_SWARM",
        "hubs_count": len(city_graph.nodes),
        "corridors_count": len(city_graph.corridors),
        "revenue_usd": clearinghouse.total_revenue_usd,
        "merkle_root": ledger.get_root_hash(),
    }


@app.websocket("/ws/telemetry")
async def ws_telemetry(websocket: WebSocket):
    await websocket.accept()
    dt = 0.016

    try:
        while True:
            t0 = time.time()
            oracle.step_pde(dt=0.04)
            platoon_state = platoon.step(dt=dt)
            ekf_state = ekf.step()
            clearing_metrics = clearinghouse.step_settlements()

            payload: Dict[str, Any] = {
                "ts": t0,
                "lyapunov_energy": round(oracle.lyapunov_energy, 2),
                "lyapunov_dot": round(oracle.lyapunov_dot, 2),
                "platoon": platoon_state,
                "transshipment": ekf_state,
                "clearinghouse": {
                    "total_revenue_usd": clearing_metrics["total_protocol_revenue_usd"],
                    "settled_count": clearing_metrics["settled_count"],
                    "merkle_root": clearing_metrics["merkle_root"],
                    "latest_tx": f"TX-{int(t0 * 1000) % 1000000:06d}_M2M_SWARM_SETTLE",
                },
            }

            await websocket.send_json(payload)
            elapsed = time.time() - t0
            await asyncio.sleep(max(0.001, dt - elapsed))

    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"WebSocket Telemetry Error: {e}")