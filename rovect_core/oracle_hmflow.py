"""
Elastic Heterogeneous Mean Field Flow (Elastic H-MFlow) PDE & GFlowNet Router.
Coupled to the 24-Hub Conurbation graph: solves Eikonal potentials Phi(u)
under real-time corridor congestion and Lyapunov shockwave stability.
"""

import math
import heapq
import random
from typing import Dict, List, Tuple, Any, Optional
from .multi_modal_city import Corridor, CITY_NODES


class ElasticHMFlowOracle:
    def __init__(self, corridors: List[Corridor]):
        self.corridors = corridors
        self.nodes = CITY_NODES
        self.prev_lyapunov_v = 10.0
        self.lyapunov_energy = 10.0
        self.lyapunov_dot = -0.35
        self.shockwave_detected = False

    def solve_eikonal_potentials(
        self, corridor_loads: List[int], dest_id: str
    ) -> Dict[str, float]:
        """
        Solves discrete Bellman / Eikonal node potentials Phi(u) to dest_id.
        Incorporate non-linear BPR congestion elasticity:
        c_e(rho_e) = c_0 * [1 + 0.45 * (rho_e / kappa_e)^1.6] + Omega_obs
        """
        adj: Dict[str, List[Tuple[str, float]]] = {k: [] for k in self.nodes}

        for c in self.corridors:
            load = corridor_loads[c.cid] if c.cid < len(corridor_loads) else 0
            congestion = 1.0 + 0.45 * math.pow(load / max(1.0, c.capacity), 1.6)
            penalty = 9000.0 if c.is_blocked else 0.0
            eff_cost = c.base_cost * congestion + penalty

            adj[c.u].append((c.v, eff_cost))
            adj[c.v].append((c.u, eff_cost))

        phi: Dict[str, float] = {k: float("inf") for k in self.nodes}
        phi[dest_id] = 0.0
        pq: List[Tuple[float, str]] = [(0.0, dest_id)]

        while pq:
            d, curr = heapq.heappop(pq)
            if d > phi[curr]:
                continue
            for nxt, weight in adj[curr]:
                if d + weight < phi[nxt]:
                    phi[nxt] = d + weight
                    heapq.heappush(pq, (phi[nxt], nxt))

        return phi

    def update_lyapunov_stability(self, corridor_loads: List[int], dt: float = 0.16) -> Dict[str, Any]:
        """
        Evaluates candidate Lyapunov Function:
        V(t) = 0.5 * sum_e (max(0, rho_e - 0.7 * kappa_e))^2
        """
        v_sum = 0.0
        max_load = 0
        any_blocked = any(c.is_blocked for c in self.corridors)

        for c in self.corridors:
            load = corridor_loads[c.cid] if c.cid < len(corridor_loads) else 0
            if load > max_load:
                max_load = load
            overload = max(0.0, load - c.capacity * 0.70)
            v_sum += 0.5 * overload * overload

        v_dot = (v_sum - self.prev_lyapunov_v) / max(0.001, dt)
        self.prev_lyapunov_v = v_sum
        self.lyapunov_energy = round(v_sum, 2)
        self.lyapunov_dot = round(v_dot, 2)
        self.shockwave_detected = any_blocked or (v_dot > 25.0)

        return {
            "lyapunov_energy": self.lyapunov_energy,
            "lyapunov_dot": self.lyapunov_dot,
            "shockwave_detected": self.shockwave_detected,
            "max_corridor_load": max_load,
        }


class GFlowNetRouter:
    """Samples forward transitions strictly over the cycle-free DAG oriented along -grad(Phi)."""

    def __init__(self, corridors: List[Corridor]):
        self.corridors = corridors

    def sample_next_hop(
        self,
        current_node: str,
        dest_id: str,
        phi: Dict[str, float],
        corridor_loads: List[int],
    ) -> Optional[Tuple[str, int, str]]:
        if current_node == dest_id:
            return None

        current_phi = phi.get(current_node, float("inf"))
        candidates = []

        for c in self.corridors:
            neighbor = None
            if c.u == current_node:
                neighbor = c.v
            elif c.v == current_node:
                neighbor = c.u
            if not neighbor:
                continue

            next_phi = phi.get(neighbor, float("inf"))
            # Strict DAG orientation condition: Phi(neighbor) < Phi(current)
            if next_phi < current_phi - 0.01:
                load = corridor_loads[c.cid] if c.cid < len(corridor_loads) else 0
                eff_cost = c.base_cost * (1.0 + 0.45 * math.pow(load / max(1.0, c.capacity), 1.6))
                if c.is_blocked:
                    eff_cost += 9000.0

                slack = max(0.0, eff_cost + next_phi - current_phi)
                candidates.append((neighbor, c.cid, c.mode, slack))

        if not candidates:
            return None

        # Boltzmann Forward Sampling: P_F(v|u) proportional to exp(-beta * slack)
        beta = 0.22
        weights = [math.exp(-beta * min(80.0, cand[3])) for cand in candidates]
        total_w = sum(weights)

        r = random.uniform(0.0, total_w)
        for i, cand in enumerate(candidates):
            r -= weights[i]
            if r <= 0.0:
                return cand[0], cand[1], cand[2]

        last = candidates[-1]
        return last[0], last[1], last[2]


# Backward-compatible alias
GFlowNetTrajectoryBalance = GFlowNetRouter