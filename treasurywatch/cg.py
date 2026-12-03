"""Minimal CoinGecko API client (stdlib only).

Works keyless against the public API, or with a key from the environment:
  COINGECKO_API_KEY        demo or pro/analyst key (never commit it)
  COINGECKO_API_PLAN       "demo" (default for keyless/demo) or "pro"
  COINGECKO_API_BASE       override base URL
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

PUBLIC_BASE = "https://api.coingecko.com/api/v3"
PRO_BASE = "https://pro-api.coingecko.com/api/v3"


class CoinGeckoError(RuntimeError):
    pass


class CoinGecko:
    def __init__(self, api_key: str | None = None, plan: str | None = None,
                 base: str | None = None, min_interval: float = 0.0):
        self.api_key = api_key if api_key is not None else os.environ.get("COINGECKO_API_KEY", "")
        self.plan = (plan or os.environ.get("COINGECKO_API_PLAN") or ("demo")).lower()
        default_base = PRO_BASE if (self.api_key and self.plan == "pro") else PUBLIC_BASE
        self.base = (base or os.environ.get("COINGECKO_API_BASE") or default_base).rstrip("/")
        # keyless public API is rate limited; pace requests gently
        self.min_interval = min_interval if min_interval else (0.0 if self.api_key else 2.2)
        self._last = 0.0
        self.calls = 0

    def _headers(self) -> dict:
        h = {"accept": "application/json", "user-agent": "treasurywatch/0.1 (+hackathon)"}
        if self.api_key:
            h["x-cg-pro-api-key" if self.plan == "pro" else "x-cg-demo-api-key"] = self.api_key
        return h

    def get(self, path: str, params: dict | None = None, retries: int = 6):
        url = f"{self.base}/{path.lstrip('/')}"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        delay = 8.0
        for attempt in range(retries):
            wait = self.min_interval - (time.time() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.time()
            try:
                req = urllib.request.Request(url, headers=self._headers())
                with urllib.request.urlopen(req, timeout=30) as r:
                    self.calls += 1
                    return json.load(r)
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                    retry_after = e.headers.get("retry-after")
                    time.sleep(float(retry_after) if retry_after and retry_after.isdigit() else delay)
                    delay = min(delay * 1.7, 60)
                    continue
                raise CoinGeckoError(f"HTTP {e.code} for {path}") from e
            except (urllib.error.URLError, TimeoutError) as e:
                if attempt < retries - 1:
                    time.sleep(delay)
                    continue
                raise CoinGeckoError(f"network error for {path}: {e}") from e
        raise CoinGeckoError(f"gave up on {path}")

    # --- endpoints used by TreasuryWatch -------------------------------
    def treasury_by_coin(self, coin_id: str) -> dict:
        return self.get(f"companies/public_treasury/{coin_id}")

    def treasury_entity(self, entity_id: str) -> dict:
        return self.get(f"public_treasury/{entity_id}")

    def entities(self, entity_type: str = "company") -> list:
        out, page = [], 1
        while True:
            chunk = self.get("entities/list", {"entity_type": entity_type, "per_page": 250, "page": page})
            if not chunk:
                return out
            out += chunk
            if len(chunk) < 250:
                return out
            page += 1

    def market_chart(self, coin_id: str, days: int = 90) -> dict:
        return self.get(f"coins/{coin_id}/market_chart",
                        {"vs_currency": "usd", "days": days, "interval": "daily"})

    def onchain_token_price(self, network: str, address: str) -> float:
        """On-chain (DEX-aggregated) token price. Keyed plans use CoinGecko's /onchain endpoint;
        keyless falls back to the public GeckoTerminal API (same on-chain data family)."""
        if self.api_key:
            d = self.get(f"onchain/simple/networks/{network}/token_price/{address}")
        else:
            req = urllib.request.Request(
                f"https://api.geckoterminal.com/api/v2/simple/networks/{network}/token_price/{address}",
                headers=self._headers())
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.load(r)
        return float(d["data"]["attributes"]["token_prices"][address])
