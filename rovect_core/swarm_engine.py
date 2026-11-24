"""
Planetary Swarm Simulation Engine: 2,500+ Heterogeneous Autonomous Agents.
Vectorized execution covering Class-8 Semis, Urban Electric Vans,
Autonomous Yard Tugs, and Cargo Drones.
"""

import math
import numpy as np
from typing import Dict, List, Any


class VehicleAgent:
    def __init__(self, vehicle_id: str, v_type: str, oem: str, x: float, y: float, mass: float):
        self.id = vehicle_id
        self.type = v_type
        self.oem = oem
        self.pos = np.array([x, y], dtype=np.float32)
        self.vel = np.array([0.0, 0.0], dtype=np.float32)
        self.mass = mass
        self.soc = float(np.random.uniform(65.0, 99.0))
        self.in_platoon = False
        self.in_transshipment = False


class SwarmEngine:
    def __init__(self, n_agents: int = 2500, world_size: float = 1000.0):
        self.n = n_agents
        self.world_size = world_size

        # Vectorized states for 2,500 agents
        np.random.seed(42)
        self.pos = np.random.uniform(50.0, world_size - 50.0, (n_agents, 2)).astype(np.float32)
        self.vel = np.random.randn(n_agents, 2).astype(np.float32) * 1.5

        # Vehicle types: 45% Semis, 35% Urban Vans, 10% Yard Tugs, 10% Drones
        type_choices = ["CLASS_8_SEMI", "URBAN_VAN", "YARD_TUG", "CARGO_DRONE"]
        type_probs = [0.45, 0.35, 0.10, 0.10]
        self.types = np.random.choice(type_choices, size=n_agents, p=type_probs)

        # Heterogeneous Masses (kg)
        mass_map = {
            "CLASS_8_SEMI": 36000.0,
            "URBAN_VAN": 4200.0,
            "YARD_TUG": 18000.0,
            "CARGO_DRONE": 650.0,
        }
        self.masses = np.array([mass_map[t] for t in self.types], dtype=np.float32)

        # OEMs: Cross-OEM federation
        oem_choices = ["Kodiak", "Mercedes-Benz", "Volvo", "Tesla", "Orcadel Synthetic"]
        self.oems = np.random.choice(oem_choices, size=n_agents)

        # Platoon and transshipment link metrics
        self.active_platoons_count = 0
        self.active_transshipments_count = 0

    def step(self, v_x_field: np.ndarray, v_y_field: np.ndarray, grid_res: int, dt: float = 0.016):
        """Vectorized execution step for 2,500 agents."""
        # 1. Sample drift from Elastic H-MFlow PDE field
        norm_x = np.clip(self.pos[:, 0] / self.world_size * (grid_res - 1), 0, grid_res - 1).astype(int)
        norm_y = np.clip(self.pos[:, 1] / self.world_size * (grid_res - 1), 0, grid_res - 1).astype(int)

        drift_x = v_x_field[norm_y, norm_x] * 12.0
        drift_y = v_y_field[norm_y, norm_x] * 12.0
        drift = np.stack([drift_x, drift_y], axis=1)

        # 2. Update velocities with momentum and corridor boundary confinement
        self.vel = 0.88 * self.vel + 0.12 * drift
        speed = np.linalg.norm(self.vel, axis=1, keepdims=True)
        max_speed = 18.0
        self.vel = np.where(speed > max_speed, (self.vel / (speed + 1e-5)) * max_speed, self.vel)

        # 3. Position update with toroidal wrapping
        self.pos = (self.pos + self.vel * (dt * 60.0)) % self.world_size

        # 4. Fast Spatial Proximity for Platoons and Kinetic Baton Passes
        # Sample subset to evaluate active links in real-time
        lead_indices = np.where(self.types == "CLASS_8_SEMI")[0][:300]
        follow_indices = np.where(self.types == "CLASS_8_SEMI")[0][300:600]
        dist_platoon = np.linalg.norm(self.pos[lead_indices] - self.pos[follow_indices], axis=1)
        self.active_platoons_count = int(np.sum(dist_platoon < 35.0))

        van_indices = np.where(self.types == "URBAN_VAN")[0][:300]
        dist_transship = np.linalg.norm(self.pos[lead_indices] - self.pos[van_indices], axis=1)
        self.active_transshipments_count = int(np.sum(dist_transship < 25.0))

    def get_compressed_sample(self, sample_size: int = 120) -> List[Dict[str, Any]]:
        """Returns representative high-fidelity tracking nodes for live HUD telemetry."""
        indices = np.linspace(0, self.n - 1, sample_size, dtype=int)
        nodes = []
        for idx in indices:
            speed_kmh = float(np.linalg.norm(self.vel[idx]) * 5.5)
            nodes.append({
                "id": f"ROV-{idx:04d}",
                "type": self.types[idx],
                "oem": self.oems[idx],
                "x": round(float(self.pos[idx, 0]), 1),
                "y": round(float(self.pos[idx, 1]), 1),
                "speed_kmh": round(speed_kmh, 1),
                "mass_ton": round(float(self.masses[idx] / 1000.0), 1),
            })
        return nodes