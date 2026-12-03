"""Tiny Solana JSON-RPC reader: on-chain SOL supply + epoch (no wallet/keys needed)."""
from __future__ import annotations

import json
import os
import urllib.request

DEFAULT_RPC = "https://api.mainnet-beta.solana.com"
LAMPORTS_PER_SOL = 1_000_000_000


def rpc(method: str, params: list | None = None, url: str | None = None):
    url = url or os.environ.get("SOLANA_RPC_URL", DEFAULT_RPC)
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or []}).encode()
    req = urllib.request.Request(url, data=body, headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if "error" in out:
        raise RuntimeError(f"solana rpc error: {out['error']}")
    return out["result"]


def onchain_snapshot(url: str | None = None) -> dict:
    sup = rpc("getSupply", [{"excludeNonCirculatingAccountsList": True}], url)
    epoch = rpc("getEpochInfo", [], url)
    return {
        "rpc": url or os.environ.get("SOLANA_RPC_URL", DEFAULT_RPC),
        "slot": sup["context"]["slot"],
        "total_supply_sol": sup["value"]["total"] / LAMPORTS_PER_SOL,
        "circulating_supply_sol": sup["value"]["circulating"] / LAMPORTS_PER_SOL,
        "non_circulating_sol": sup["value"]["nonCirculating"] / LAMPORTS_PER_SOL,
        "epoch": epoch["epoch"],
        "epoch_slot_index": epoch["slotIndex"],
        "slots_in_epoch": epoch["slotsInEpoch"],
    }
