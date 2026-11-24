"""
Rovect Swarm OS: The Planetary Operating System for the Autonomous Physical Internet.
Core Algorithmic Engines and Multi-Modal Swarm Substrates.
"""

__version__ = "6.0.0"
__author__ = "Rovect Chief AI Architecture & Quantitative Logistics Group"

from .multi_modal_city import (
    ConurbationSwarmEngine,
    CITY_NODES,
    RAW_CORRIDORS,
    Corridor,
    SwarmPacket,
)
from .oracle_hmflow import (
    ElasticHMFlowOracle,
    GFlowNetRouter,
    GFlowNetTrajectoryBalance,
)
from .liquid_platooning import (
    ContinuousLiquidNetwork,
    ControlBarrierFunction,
    KineticTransshipmentEKF,
    PlatoonController,
)
from .swarm_clearinghouse import (
    SwarmClearinghouse,
    MerkleDAGLedger,
    EscrowStatus,
)

__all__ = [
    "ConurbationSwarmEngine",
    "CITY_NODES",
    "RAW_CORRIDORS",
    "Corridor",
    "SwarmPacket",
    "ElasticHMFlowOracle",
    "GFlowNetRouter",
    "GFlowNetTrajectoryBalance",
    "ContinuousLiquidNetwork",
    "ControlBarrierFunction",
    "KineticTransshipmentEKF",
    "PlatoonController",
    "SwarmClearinghouse",
    "MerkleDAGLedger",
    "EscrowStatus",
]