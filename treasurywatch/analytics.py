"""Pure functions: turn CoinGecko public-treasury data into risk metrics.

Nothing here touches the network, so it is fully unit-testable.

Definitions (all numbers come from CoinGecko's public-treasury endpoints):
  spot            = current_value_usd / amount             (implied coin price)
  avg_cost        = total_entry_value_usd / amount         (only when disclosed, > 0)
  pnl_pct         = spot / avg_cost - 1
  breakeven_rally = avg_cost / spot - 1                    (how far the coin must rise to reach cost)
  buffer          = 1 - avg_cost / spot                    (how far it can fall before hitting cost; > 0 only if in profit)
  m_nav           = CoinGecko's company mNAV (market cap / treasury value); held constant in stress tests
"""
from __future__ import annotations

from typing import Optional

TIERS = [
    (75, "Critical"),
    (55, "High"),
    (35, "Elevated"),
    (15, "Moderate"),
    (0, "Low"),
]


def _num(x) -> Optional[float]:
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def normalize(entity: dict, coin_id: str) -> Optional[dict]:
    """Flatten one /public_treasury/{id} payload into a per-(company, coin) record."""
    hold = next((h for h in entity.get("holdings", []) if h.get("coin_id") == coin_id), None)
    if not hold:
        return None
    amount = _num(hold.get("amount")) or 0.0
    value = _num(hold.get("current_value_usd")) or 0.0
    if amount <= 0 or value <= 0:
        return None
    entry = _num(hold.get("total_entry_value_usd"))
    entry = entry if entry and entry > 0 else None  # 0 / null == not disclosed
    total_treasury = _num(entity.get("total_treasury_value_usd")) or value
    mnav = _num(entity.get("m_nav"))
    rec = {
        "id": entity.get("id"),
        "name": entity.get("name"),
        "symbol": entity.get("symbol"),
        "country": entity.get("country"),
        "website": entity.get("website_url"),
        "coin": coin_id,
        "amount": amount,
        "value_usd": value,
        "spot": value / amount,
        "entry_usd": entry,
        "avg_cost": (entry / amount) if entry else None,
        "pct_of_supply": _num(hold.get("percentage_of_total_supply")),
        "share_of_treasury": _num(hold.get("entity_value_usd_percentage")),
        "total_treasury_usd": total_treasury,
        "m_nav": mnav,
    }
    rec.update(position_metrics(rec))
    rec["risk_score"], rec["risk_tier"], rec["risk_parts"] = risk(rec)
    return rec


def position_metrics(rec: dict) -> dict:
    spot, cost, entry, value = rec["spot"], rec.get("avg_cost"), rec.get("entry_usd"), rec["value_usd"]
    if cost:
        return {
            "pnl_usd": value - entry,
            "pnl_pct": spot / cost - 1,
            "breakeven_rally": max(cost / spot - 1, 0.0),
            "buffer": max(1 - cost / spot, 0.0),
            "underwater": spot < cost,
        }
    return {"pnl_usd": None, "pnl_pct": None, "breakeven_rally": None, "buffer": None, "underwater": None}


def _clip(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def risk(rec: dict) -> tuple[int, str, dict]:
    """Transparent 0-100 heuristic (higher = more fragile). Not investment advice.

    cost basis (50): underwater depth, or thin buffer when in profit
    mNAV       (30): equity trading below treasury value (mNAV < 1) signals stress
    opacity    (20): cost basis not disclosed
    """
    parts = {"cost_basis": 0.0, "mnav": 0.0, "opacity": 0.0}
    if rec.get("avg_cost"):
        if rec["underwater"]:
            parts["cost_basis"] = 25 + 25 * _clip(-rec["pnl_pct"] / 0.6)  # -60% or worse = full 50
        else:
            parts["cost_basis"] = 25 * _clip((0.25 - rec["buffer"]) / 0.25)  # <25% buffer ramps up
    else:
        parts["opacity"] = 20.0
    if rec.get("m_nav") is not None and rec["m_nav"] < 1:
        parts["mnav"] = 30 * _clip((1 - rec["m_nav"]) / 0.5)  # mNAV 0.5 or lower = full 30
    score = round(sum(parts.values()))
    tier = next(label for floor, label in TIERS if score >= floor)
    return score, tier, {k: round(v, 1) for k, v in parts.items()}


def shock(rec: dict, pct: float) -> dict:
    """Re-price one position after the coin moves by `pct` (e.g. -0.3 = -30%).

    mNAV is deliberately held at today's reported level: equity prices do not move
    mechanically with the coin, so we do not invent a beta. Only value and P&L re-price.
    """
    f = 1 + pct
    value = rec["value_usd"] * f
    entry = rec.get("entry_usd")
    return {
        "value_usd": value,
        "spot": rec["spot"] * f,
        "pnl_usd": (value - entry) if entry else None,
        "pnl_pct": (value / entry - 1) if entry else None,
        "underwater": (value < entry) if entry else None,
        "m_nav": rec.get("m_nav"),
    }


def cohort(records: list[dict], pct: float = 0.0) -> dict:
    """Aggregate stats for a list of records after a price move."""
    shocked = [shock(r, pct) for r in records]
    disclosed = [(r, s) for r, s in zip(records, shocked) if r.get("entry_usd")]
    n_under = sum(1 for _, s in disclosed if s["underwater"])
    value = sum(s["value_usd"] for s in shocked)
    entry = sum(r["entry_usd"] for r, _ in disclosed)
    disclosed_value = sum(s["value_usd"] for _, s in disclosed)
    below_nav = [s for s in shocked if s["m_nav"] is not None and s["m_nav"] < 1]
    return {
        "companies": len(records),
        "total_value_usd": value,
        "disclosed_cost_n": len(disclosed),
        "underwater_n": n_under,
        "disclosed_entry_usd": entry,
        "disclosed_value_usd": disclosed_value,
        "unrealized_pnl_usd": disclosed_value - entry if disclosed else None,
        "unrealized_pnl_pct": (disclosed_value / entry - 1) if entry else None,
        "below_nav_n": len(below_nav),
        "mnav_known_n": sum(1 for s in shocked if s["m_nav"] is not None),
    }


def weighted_avg_cost(records: list[dict]) -> Optional[float]:
    d = [r for r in records if r.get("avg_cost")]
    amt = sum(r["amount"] for r in d)
    return sum(r["entry_usd"] for r in d) / amt if amt else None


SCENARIOS = [-0.7, -0.5, -0.3, -0.1, 0.0, 0.25, 0.5, 1.0, 2.0]


def scenario_table(records: list[dict]) -> list[dict]:
    return [{"shock": s, **cohort(records, s)} for s in SCENARIOS]
