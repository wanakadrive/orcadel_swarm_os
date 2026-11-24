"""
ORCADEL Swarm OS: Fully Integrated High-Frequency Telemetry Server.
Couples ConurbationSwarmEngine, Elastic H-MFlow PDE, GFlowNet, LNN/LTC, EKF,
and the 1.5% Clearinghouse Merkle DAG in a 60 Hz real-time loop.
"""

import asyncio
import time
from typing import Dict, Any, List
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .multi_modal_city import ConurbationSwarmEngine
from .oracle_hmflow import ElasticHMFlowOracle, GFlowNetRouter
from .liquid_platooning import PlatoonController, KineticTransshipmentEKF
from .swarm_clearinghouse import SwarmClearinghouse, MerkleDAGLedger

app = FastAPI(title="Rovect Swarm OS Industrial Prototype Engine", version="6.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Unified Engine Initialization
engine = ConurbationSwarmEngine()
engine.configure_swarm(n_packets=1000, dest_id="DEST_FAB", continuous=True)

oracle = ElasticHMFlowOracle(engine.corridors)
gflownet = GFlowNetRouter(engine.corridors)
platoon = PlatoonController()
ekf = KineticTransshipmentEKF()
ledger = MerkleDAGLedger()
clearinghouse = SwarmClearinghouse(ledger)


@app.get("/api/state")
async def get_state():
    return {
        "status": "SWARM_KERNEL_60HZ_OPERATIONAL",
        "active_destination": engine.active_destination,
        "packets_count": len(engine.packets),
        "assembled_count": engine.assembled_count,
        "revenue_usd": clearinghouse.total_revenue_usd,
        "merkle_root": ledger.get_root_hash(),
    }


@app.post("/api/action/configure")
async def configure(payload: Dict[str, Any]):
    n_packets = payload.get("n_packets", 1000)
    dest_id = payload.get("dest_id", "DEST_FAB")
    continuous = payload.get("continuous", True)
    engine.configure_swarm(n_packets, dest_id, continuous)
    return {"status": "CONFIGURED", "n_packets": n_packets, "dest_id": dest_id}


@app.post("/api/action/obstacle")
async def set_obstacle(payload: Dict[str, Any]):
    corridor_ids = payload.get("corridor_ids", [])
    active = payload.get("active", False)
    engine.set_corridor_obstacle(corridor_ids, active)
    return {"status": "OBSTACLE_UPDATED", "corridors": corridor_ids, "active": active}


@app.websocket("/ws/telemetry")
async def ws_telemetry(websocket: WebSocket):
    await websocket.accept()
    dt = 0.016

    try:
        while True:
            t0 = time.time()

            # 1. Step Unified Physical Engine
            corridor_densities = engine.get_corridor_densities()
            phi = oracle.solve_eikonal_potentials(corridor_densities, engine.active_destination)
            stability = oracle.update_lyapunov_stability(corridor_densities, dt=dt)

            # Advance packets in-flight
            for p in engine.packets:
                if p.assembled:
                    if engine.continuous_mode:
                        import random
                        start_hub = random.choice(engine.origins)
                        hop = gflownet.sample_next_hop(start_hub, engine.active_destination, phi, corridor_densities)
                        if hop:
                            p.from_node = start_hub
                            p.to_node = hop[0]
                            p.corridor_id = hop[1]
                            p.mode = hop[2]
                            p.progress = 0.0
                            p.assembled = False
                    continue

                if p.release_delay > 0:
                    p.release_delay -= 1
                    continue

                # Progress along corridor
                step_rate = 0.012 if p.mode == "DRONE" else 0.009 if p.mode == "HIGHWAY" else 0.007
                p.progress += step_rate * p.speed_jitter

                if p.progress >= 1.0:
                    clearinghouse.settle_hop(28.0)

                    if p.to_node == engine.active_destination:
                        p.assembled = True
                        engine.assembled_count += 1
                        continue

                    next_hop = gflownet.sample_next_hop(p.to_node, engine.active_destination, phi, corridor_densities)
                    if not next_hop:
                        p.assembled = True
                        engine.assembled_count += 1
                        continue

                    p.from_node = p.to_node
                    p.to_node = next_hop[0]
                    p.corridor_id = next_hop[1]
                    p.mode = next_hop[2]
                    p.progress = 0.0

            # Step physical controllers
            platoon_state = platoon.step(dt=dt)
            ekf_state = ekf.step()

            # 2. Pack Broadcast Telemetry
            payload = {
                "ts": t0,
                "lyapunov_energy": stability["lyapunov_energy"],
                "lyapunov_dot": stability["lyapunov_dot"],
                "shockwave_detected": stability["shockwave_detected"],
                "platoon": platoon_state,
                "transshipment": ekf_state,
                "clearinghouse": {
                    "total_revenue_usd": clearinghouse.total_revenue_usd,
                    "settled_count": clearinghouse.settled_count,
                    "merkle_root": ledger.get_root_hash(),
                    "latest_tx": f"TX-{int(t0 * 1000) % 1000000:06d}_M2M_SETTLE",
                },
            }

            await websocket.send_json(payload)
            elapsed = time.time() - t0
            await asyncio.sleep(max(0.001, dt - elapsed))

    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"WebSocket Loop Error: {e}")