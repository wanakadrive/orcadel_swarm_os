"""
Orcadel Core Engine: Lean Physical Internet Orchestration (DIR + DAC) & Edge Safety Physics.
"""

__version__ = "2.0.0-lean-pi"

from .multi_modal_city import (
    COMMERCIAL_HUBS,
    COMMERCIAL_CORRIDORS,
    haversine_km,
    CommercialCorridorGraph,
)
from .pi_router import (
    PhysicalInternetRouter,
    DynamicAdaptiveConsolidator,
    ShipmentLot,
    CARGO_DNA,
    CORRIDOR_CAPACITIES,
)
from .liquid_platooning import (
    ContinuousLiquidNetwork,
    ControlBarrierFunction,
    KineticTransshipmentEKF,
    PlatoonController,
)

__all__ = [
    "COMMERCIAL_HUBS",
    "COMMERCIAL_CORRIDORS",
    "haversine_km",
    "CommercialCorridorGraph",
    "PhysicalInternetRouter",
    "DynamicAdaptiveConsolidator",
    "ShipmentLot",
    "CARGO_DNA",
    "CORRIDOR_CAPACITIES",
    "ContinuousLiquidNetwork",
    "ControlBarrierFunction",
    "KineticTransshipmentEKF",
    "PlatoonController",
]
