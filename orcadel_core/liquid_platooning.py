"""
Orcadel Execution Edge: Continuous-Time Liquid Neural Network (LTC / RK4),
Control Barrier Functions (CBFs), and 4-State Extended Kalman Filter (EKF).
"""

import math
from typing import Dict, Tuple, Any
import numpy as np


class ContinuousLiquidNetwork:
    """
    Continuous-Time Neural ODE Solver integrated via 4th-Order Runge-Kutta (RK4):
    dx/dt = -[ 1/tau_0 + f(x, u) ] * x + g(u)
    Dynamically compresses effective time-constant tau_eff under turbulent wake pressure.
    """

    def __init__(self):
        self.tau_nominal = 0.35
        self.state = np.zeros(4, dtype=np.float64)
        self.W_u = np.array([
            [2.5, -2.0, 0.5, 0.1],
            [-1.0, 2.8, -0.4, 0.1],
            [0.1, -0.2, 1.2, 0.0],
            [0.5, 0.6, -0.2, 0.5],
        ], dtype=np.float64)

    def rk4_step(self, u: np.ndarray, dt: float = 0.016) -> Tuple[np.ndarray, float]:
        u_arr = np.asarray(u, dtype=np.float64)

        def f(s: np.ndarray) -> Tuple[np.ndarray, float]:
            # Sigmoid conductance gate accelerating effective time constant under wake pressure
            gate = 1.0 / (1.0 + math.exp(-(float(u_arr[2]) * 2.5 - 0.4)))
            tau_eff = float(self.tau_nominal / (1.0 + self.tau_nominal * gate * 14.0))
            ds = -(1.0 / tau_eff) * s + np.tanh(np.dot(self.W_u, u_arr))
            return ds, tau_eff

        k1, tau_eff = f(self.state)
        k2, _ = f(self.state + 0.5 * dt * k1)
        k3, _ = f(self.state + 0.5 * dt * k2)
        k4, _ = f(self.state + dt * k3)

        self.state += (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        return self.state, tau_eff


class ControlBarrierFunction:
    """
    Control Barrier Function (CBF) enforcing Nagumo forward-invariance:
    h(Delta_p, v_l, v_f) = Delta_p - d_min - [1/(2*mu*g)] * [ (M_f/M_l)*v_f^2 - v_l^2 ] >= 0
    """

    MU = 0.82
    GRAVITY = 9.80665
    D_MIN = 0.80

    def evaluate_barrier(
        self, gap: float, v_l: float, v_f: float, m_l: float = 36000.0, m_f: float = 36000.0
    ) -> Tuple[float, float, bool]:
        mass_ratio = m_f / max(100.0, m_l)
        momentum_term = (1.0 / (2.0 * self.MU * self.GRAVITY)) * (mass_ratio * (v_f ** 2) - (v_l ** 2))
        safe_dist = self.D_MIN + max(0.0, momentum_term)
        h = gap - safe_dist
        return round(float(h), 3), round(float(safe_dist), 3), bool(h >= 0.0)

    def max_safe_follower_speed(
        self, gap: float, v_l: float, m_l: float = 36000.0, m_f: float = 36000.0
    ) -> float:
        """Maximum follower velocity (m/s) preserving h >= 0 under emergency braking."""
        mass_ratio = m_f / max(100.0, m_l)
        headroom = max(0.0, gap - self.D_MIN)
        v_f_sq = ((2.0 * self.MU * self.GRAVITY * headroom) + (v_l ** 2)) / max(1e-6, mass_ratio)
        return math.sqrt(max(0.0, v_f_sq))


class KineticTransshipmentEKF:
    """
    4-State Extended Kalman Filter for High-Speed Zero-Dwell Moving Transshipment.
    State vector x = [dx, dy, dvx, dvy]^T; fuses UWB range and optical bearing.
    """

    def __init__(self):
        self.reset_approach()
        self.Q = np.diag([1e-4, 1e-4, 4e-4, 4e-4])
        self.R = np.diag([9e-4, 2.5e-3])  # UWB range (~3cm std), optical bearing (~0.05 rad std)

    def reset_approach(self, dx: float = 0.45, dy: float = 0.12, dvx: float = -0.15, dvy: float = -0.04):
        self.x = np.array([dx, dy, dvx, dvy], dtype=np.float64)
        self.P = np.eye(4, dtype=np.float64) * 0.04

    def step(self, dt: float = 0.033) -> Dict[str, Any]:
        # 1. Closed-loop docking controller process transition F
        kp, kd = 1.4, 1.8
        F = np.array([
            [1.0, 0.0, dt, 0.0],
            [0.0, 1.0, 0.0, dt],
            [-kp * dt, 0.0, max(0.0, 1.0 - kd * dt), 0.0],
            [0.0, -kp * dt, 0.0, max(0.0, 1.0 - kd * dt)],
        ], dtype=np.float64)

        x_pred = F @ self.x
        P_pred = F @ self.P @ F.T + self.Q

        # 2. Nonlinear UWB range + optical bearing measurement model h(x)
        px, py = float(x_pred[0]), float(x_pred[1])
        r = max(1e-4, math.hypot(px, py))
        theta = math.atan2(py, px)
        z_pred = np.array([r, theta], dtype=np.float64)

        # Simulated sensor measurement converging with small deterministic micro-jitter
        z_meas = np.array([
            max(0.0, r * 0.94),
            theta * 0.96,
        ], dtype=np.float64)

        # Analytic measurement Jacobian H = dh/dx
        H = np.array([
            [px / r, py / r, 0.0, 0.0],
            [-py / (r * r), px / (r * r), 0.0, 0.0],
        ], dtype=np.float64)

        y = z_meas - z_pred
        y[1] = (y[1] + math.pi) % (2.0 * math.pi) - math.pi

        S = H @ P_pred @ H.T + self.R
        K = P_pred @ H.T @ np.linalg.inv(S)

        self.x = x_pred + K @ y
        I_KH = np.eye(4, dtype=np.float64) - K @ H
        self.P = I_KH @ P_pred @ I_KH.T + K @ self.R @ K.T

        dist = float(math.hypot(self.x[0], self.x[1]))
        speed = float(math.hypot(self.x[2], self.x[3]))

        return {
            "docking_distance_m": round(dist, 3),
            "relative_speed_mps": round(speed, 3),
            "covariance_trace": round(float(np.trace(self.P)), 5),
            "latch_verified": bool(dist < 0.25 and speed < 0.10),
        }


class PlatoonController:
    """Coordinates LTC/RK4 wake tracking and CBF safety barrier enforcement."""

    def __init__(self):
        self.lnn = ContinuousLiquidNetwork()
        self.cbf = ControlBarrierFunction()
        self.current_gap = 1.20

    def step(
        self,
        dt: float = 0.016,
        v_lead_mps: float = 25.0,
        v_follow_mps: float = 25.0,
        target_gap_m: float = 1.20,
        wake_turbulence: float = 0.72,
    ) -> Dict[str, Any]:
        h_raw, safe_dist, _ = self.cbf.evaluate_barrier(self.current_gap, v_lead_mps, v_follow_mps)
        desired_gap = max(target_gap_m, safe_dist + 0.08)

        u = np.array([
            self.current_gap - desired_gap,
            v_follow_mps - v_lead_mps,
            wake_turbulence,
            0.02,
        ], dtype=np.float64)
        state, tau_eff = self.lnn.rk4_step(u, dt)

        # Smooth physical gap actuation clipped to maintain forward invariance
        gap_rate = -1.5 * (self.current_gap - desired_gap) + 0.05 * float(state[0])
        self.current_gap = max(safe_dist + 0.002, min(40.0, self.current_gap + gap_rate * dt))

        h, safe_dist, is_safe = self.cbf.evaluate_barrier(self.current_gap, v_lead_mps, v_follow_mps)
        drag_reduction = round(float(0.28 * math.exp(-0.25 * self.current_gap) * 100.0), 1)

        return {
            "current_gap_m": round(self.current_gap, 2),
            "effective_tau_sec": round(tau_eff, 4),
            "cbf_barrier_h": h,
            "cbf_safe_dist_m": safe_dist,
            "cbf_is_safe": is_safe,
            "drag_reduction_pct": drag_reduction,
        }
