"""
Commercial Moat: Swarm Clearinghouse, M2M Smart Escrow,
1.5% Autonomous Protocol Fee, and SHA-256 Merkle DAG Fault Ledger.
"""

import time
import json
import hashlib
from typing import Dict, List, Any


class EscrowStatus:
    CONTRACT_LOCKED = "CONTRACT_LOCKED"
    LATCH_VERIFIED = "LATCH_VERIFIED"
    M2M_SETTLED = "M2M_SETTLED"


class MerkleDAGLedger:
    def __init__(self):
        self.nodes: Dict[str, Dict[str, Any]] = {}
        self.leaf_hashes: List[str] = []
        genesis = self._create_node("GENESIS", {"system": "ROVECT_SWARM_OS_INITIALIZED"}, [])
        self.nodes[genesis["hash"]] = genesis
        self.leaf_hashes.append(genesis["hash"])

    def _create_node(self, evt: str, payload: Dict[str, Any], parents: List[str]) -> Dict[str, Any]:
        ts = time.time()
        serialized = json.dumps({"evt": evt, "payload": payload, "parents": sorted(parents), "ts": ts}, sort_keys=True)
        h = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
        return {"hash": h, "evt": evt, "payload": payload, "parents": parents, "ts": ts}

    def append_event(self, evt: str, payload: Dict[str, Any]) -> str:
        parents = self.leaf_hashes[-2:]
        node = self._create_node(evt, payload, parents)
        self.nodes[node["hash"]] = node
        self.leaf_hashes.append(node["hash"])
        if len(self.leaf_hashes) > 16:
            self.leaf_hashes.pop(0)
        return node["hash"]

    def get_root_hash(self) -> str:
        combined = "".join(sorted(self.leaf_hashes))
        return hashlib.sha256(combined.encode("utf-8")).hexdigest()


class SwarmClearinghouse:
    PROTOCOL_FEE_RATE = 0.015  # 1.5% Protocol Toll

    def __init__(self, ledger: MerkleDAGLedger):
        self.ledger = ledger
        self.total_revenue_usd = 548910.85
        self.settled_count = 52140

    def settle_hop(self, hop_value_usd: float = 28.0) -> Dict[str, Any]:
        fee = round(hop_value_usd * self.PROTOCOL_FEE_RATE, 2)
        self.total_revenue_usd += fee
        self.settled_count += 1
        tx_hash = self.ledger.append_event("M2M_HOP_SETTLED", {"gross": hop_value_usd, "fee": fee})
        return {
            "total_protocol_revenue_usd": round(self.total_revenue_usd, 2),
            "settled_count": self.settled_count,
            "latest_tx": tx_hash,
            "merkle_root": self.ledger.get_root_hash(),
        }