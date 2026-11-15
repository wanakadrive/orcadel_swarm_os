"""
Rovect Swarm OS: The Planetary-Scale Operating System for the Autonomous Physical Internet.
Core Algorithmic Engines and Vectorized Swarm Substrates.
"""

__version__ = "2.0.0-mission-control"
__author__ = "Rovect Chief AI Architecture & Quantitative Logistics Group"

from .oracle_hmflow import ElasticHMFlowOracle, GFlowNetTrajectoryBalance
from .swarm_engine import SwarmEngine, VehicleAgent
from .liquid_platooning import (
    ContinuousLiquidNetwork,
    ControlBarrierFunction,
    KineticTransshipmentEKF,
    PlatoonController,
)
from .swarm_clearinghouse import SwarmClearinghouse, MerkleDAGLedger, EscrowStatus

__all__ = [
    "ElasticHMFlowOracle",
    "GFlowNetTrajectoryBalance",
    "SwarmEngine",
    "VehicleAgent",
    "ContinuousLiquidNetwork",
    "ControlBarrierFunction",
    "KineticTransshipmentEKF",
    "PlatoonController",
    "SwarmClearinghouse",
    "MerkleDAGLedger",
    "EscrowStatus",
]