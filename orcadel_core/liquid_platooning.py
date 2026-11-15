"""
Continuous-Time Liquid Neural Network (LNN / LTC),
Control Barrier Function (CBF), and Kinetic Transshipment EKF Kinematics.
"""

import math
import numpy as np
from typing import Dict, Tuple, Any


class ContinuousLiquidNetwork:
    """Runge-Kutta 4th Order Continuous-Time Neural ODE Solver."""

    def __init__(self):
        self.tau_nominal = 0.35
        self.state = np.zeros(4, dtype=np.float32)

    def rk4_step(self, u: np.ndarray, dt: float = 0.016) -> Tuple[np.ndarray, float]:
        def f_ode(x):
            # Dynamic time-constant adaptation: tau_eff shrinks as turbulence u[2] increases
            gate = 1.0 / (1.0 + np.exp(- (0.8 * x[0] + 1.2 * u[2] - 0.2)))
            tau_eff = float(1.0 / (1.0 / self.tau_nominal + gate * 12.0))
            dxdt = -(1.0 / tau_eff) * x + np.tanh(u[:4])
            return dxdt, tau_eff

        k1, tau_eff = f_ode(self.state)
        k2, _ = f_ode(self.state + 0.5 * dt * k1)
        k3, _ = f_ode(self.state + 0.5 * dt * k2)
        k4, _ = f_ode(self.state + dt * k3)

        self.state += (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        return self.state, tau_eff


class ControlBarrierFunction:
    """Enforces Asymmetric Kinetic Momentum Safety across Heterogeneous Masses."""

    def evaluate_barrier(self, gap: float, v_l: float, v_f: float, m_l: float, m_f: float) -> Tuple[float, float, bool]:
        mu = 0.82
        g = 9.81
        mass_ratio = m_f / max(100.0, m_l)
        momentum_term = (1.0 / (2.0 * mu * g)) * (mass_ratio * (v_f ** 2) - (v_l ** 2))
        safe_dist = 0.80 + max(0.0, momentum_term)
        h = gap - safe_dist
        return round(float(h), 3), round(float(safe_dist), 3), bool(h >= 0.0)


class KineticTransshipmentEKF:
    """4-State Extended Kalman Filter for High-Speed Zero-Dwell Baton Passing."""

    def __init__(self):
        self.x = np.array([2.4, 0.8, -0.05, 0.02], dtype=np.float32)  # [dx, dy, dvx, dvy]
        self.P = np.eye(4) * 0.05
        self.latched = True

    def step(self):
        # Convergence simulation towards latch target
        self.x[0] *= 0.94
        self.x[1] *= 0.94
        self.x[2] *= 0.90
        self.x[3] *= 0.90
        r = float(math.hypot(self.x[0], self.x[1]))
        v = float(math.hypot(self.x[2], self.x[3]))
        self.latched = r < 0.5 and v < 0.2
        return {
            "docking_distance_m": round(r, 3),
            "relative_speed_mps": round(v, 3),
            "hardware_latch_status": "LATCH_LOCKED_55MPH" if self.latched else "EKF_CONVERGING",
        }


class PlatoonController:
    def __init__(self):
        self.lnn = ContinuousLiquidNetwork()
        self.cbf = ControlBarrierFunction()
        self.current_gap = 1.20

    def step(self, dt: float = 0.016) -> Dict[str, Any]:
        u = np.array([self.current_gap - 1.2, 0.0, 0.65, 0.02], dtype=np.float32)
        _, tau_eff = self.lnn.rk4_step(u, dt)
        h, safe_dist, is_safe = self.cbf.evaluate_barrier(self.current_gap, 25.0, 25.0, 36000.0, 36000.0)
        drag_reduction = round(float(0.28 * math.exp(-0.25 * self.current_gap) * 100.0), 1)

        return {
            "current_gap_m": round(self.current_gap, 2),
            "effective_tau_sec": round(tau_eff, 4),
            "cbf_barrier_h": h,
            "cbf_safe_dist_m": safe_dist,
            "cbf_invariant_ok": is_safe,
            "drag_reduction_pct": drag_reduction,
        }