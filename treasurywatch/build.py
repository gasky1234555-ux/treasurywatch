"""Fetch live data and write site/data/snapshot.json.

    python -m treasurywatch.build                # SOL (all) + ETH/BTC (top N)
    python -m treasurywatch.build --offline      # re-use cached raw payloads (tests/dev)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

from . import analytics, solana_rpc
from .cg import CoinGecko

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "data" / "snapshot.json"
RAW = ROOT / "docs" / "raw_cache.json"

WSOL = "So11111111111111111111111111111111111111112"

ASSETS = {  # coin_id -> (label, max companies)
    "solana": ("SOL", 40),
    "ethereum": ("ETH", 15),
    "bitcoin": ("BTC", 15),
}


def collect(cg: CoinGecko, log=print) -> dict:
    ents = cg.entities("company")
    by_symbol = {e["symbol"]: e for e in ents}
    raw = {"assets": {}, "entities": {}, "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    for coin, (_, limit) in ASSETS.items():
        lst = cg.treasury_by_coin(coin)
        raw["assets"][coin] = lst
        top = sorted(lst["companies"], key=lambda c: -c["total_current_value_usd"])[:limit]
        for c in top:
            ent = by_symbol.get(c["symbol"])
            if not ent:
                log(f"  skip {c['name']} ({c['symbol']}): no entity id")
                continue
            if ent["id"] not in raw["entities"]:
                log(f"  {coin}: {ent['id']}")
                raw["entities"][ent["id"]] = cg.treasury_entity(ent["id"])
    raw["sol_chart"] = cg.market_chart("solana", 90)
    try:
        raw["dex_price"] = {"sol": cg.onchain_token_price("solana", WSOL)}
    except Exception as e:  # optional cross-check
        log(f"  on-chain price unavailable: {e}")
    return raw


def build(raw: dict, chain: dict | None) -> dict:
    snap = {
        "generated_at": raw.get("fetched_at") or dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "source": "CoinGecko API (public treasury endpoints) + Solana mainnet RPC",
        "assets": {},
        "onchain": chain,
    }
    for coin, (label, limit) in ASSETS.items():
        lst = raw["assets"][coin]
        wanted = {c["symbol"] for c in sorted(lst["companies"], key=lambda c: -c["total_current_value_usd"])[:limit]}
        recs = []
        for ent in raw["entities"].values():
            if ent.get("symbol") in wanted:
                r = analytics.normalize(ent, coin)
                if r:
                    recs.append(r)
        recs.sort(key=lambda r: -r["value_usd"])
        spot = lst["total_value_usd"] / lst["total_holdings"]
        snap["assets"][coin] = {
            "label": label,
            "spot": spot,
            "total_holdings_all_companies": lst["total_holdings"],
            "total_value_usd_all_companies": lst["total_value_usd"],
            "companies_listed_by_coingecko": len(lst["companies"]),
            "companies_analysed": len(recs),
            "weighted_avg_cost": analytics.weighted_avg_cost(recs),
            "records": recs,
            "scenarios": analytics.scenario_table(recs),
        }
    prices = raw["sol_chart"]["prices"]
    snap["sol_history"] = [[int(t), round(p, 4)] for t, p in prices]
    if chain:
        held = sum(r["amount"] for r in snap["assets"]["solana"]["records"])
        chain["treasury_held_sol"] = held
        chain["treasury_pct_of_circulating"] = held / chain["circulating_supply_sol"]
        dex = (raw.get("dex_price") or {}).get("sol")
        if dex:
            cg_spot = snap["assets"]["solana"]["spot"]
            chain["dex_price_usd"] = dex
            chain["cg_spot_usd"] = cg_spot
            chain["dex_vs_cg_bps"] = (dex / cg_spot - 1) * 1e4
    return snap


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true", help="re-use docs/raw_cache.json")
    a = ap.parse_args(argv)
    if a.offline:
        raw = json.loads(RAW.read_text())
    else:
        raw = collect(CoinGecko())
        RAW.parent.mkdir(exist_ok=True)
        RAW.write_text(json.dumps(raw))
    try:
        chain = solana_rpc.onchain_snapshot()
    except Exception as e:  # on-chain panel is optional; keep going
        print("solana rpc unavailable:", e, file=sys.stderr)
        chain = None
    snap = build(raw, chain)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(snap, indent=1))
    print(f"wrote {OUT} ({OUT.stat().st_size//1024} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
