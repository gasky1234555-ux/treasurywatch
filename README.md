# TreasuryWatch — which public companies are underwater on their crypto treasuries?

A live risk monitor for listed companies that hold **SOL** (plus ETH and BTC for context). For every company CoinGecko tracks it shows cost basis vs spot, breakeven price, mNAV and a transparent risk score, and lets you drag a **price-shock slider** to see who flips underwater.

> Built for the **Long Tail** hackathon (CoinGecko API × Superteam) — **Analytics, Data & Media** track.
> Built during the hackathon window (started 2026-12-04, after the 1 Dec start).

**Repo:** https://github.com/gasky1234555-ux/treasurywatch
**Live demo:** https://treasurywatch-sol.surge.sh
**Author:** [@benhe_ai](https://x.com/benhe_ai)

![overview](docs/screenshots/01_sol_overview.png)

## What the data says (snapshot 2026-12-03 19:15 UTC, regenerate any time)

| | SOL | ETH | BTC (top 15) |
|---|---|---|---|
| Spot (CoinGecko treasury endpoint) | $67.49 | $1,582 | $51,984 |
| Companies analysed | 22 of 24 listed¹ | 15 of 35 | 15 of 181 |
| Disclose cost basis → underwater | **8 / 8** | **5 / 5** | 6 / 8 |
| Unrealized P&L on disclosed cost | **−$566.6M (−60.5%)** | −$554.7M (−41.8%) | −$24.0B (−31.3%) |
| Equity valued below treasury (mNAV < 1) | 2 / 22 | 4 / 15 | 4 / 15 |

¹ two listed companies currently report 0 SOL and are excluded.

* Holdings-weighted average SOL cost of disclosed treasuries is **$170.68**; SOL would need **+153 %** to get them to breakeven. Solana Company (HSDT) needs **+227 %** ($220.44 cost).
* Even a **SOL +100 %** move leaves **5 of 8** disclosed treasuries underwater; **+200 %** leaves 1.
* **14 of 22** SOL holders disclose no cost basis at all — including the largest, Forward Industries (46 % of tracked SOL, mNAV 0.46). The risk score penalises that opacity explicitly.
* Tracked companies hold **18.82M SOL = 3.17 %** of the **592.9M on-chain circulating supply** (Solana mainnet RPC `getSupply`).

All numbers are produced by the code in this repo from the live APIs; nothing is hand-typed. See `docs/raw_cache.json` for the exact payloads behind this snapshot.

## Run it

```bash
python3 -m unittest discover -s tests -t .   # 12 tests incl. Python↔JS model parity
python3 -m treasurywatch.build               # fetch live data -> site/data/snapshot.json  (≈2 min keyless, seconds with a key)
python3 -m http.server -d site 8000          # open http://localhost:8000
```

No dependencies beyond Python 3.10+ stdlib (Node only for the optional parity test). The site is static — host `site/` anywhere (a GitHub Actions workflow in `.github/workflows/refresh.yml` rebuilds the snapshot every 6 h and deploys to GitHub Pages).

Deep links for demos: `?coin=ethereum`, `?shock=-50`, `?coin=solana&shock=100`.

Config (see `.env.example`; **never commit keys**): `COINGECKO_API_KEY`, `COINGECKO_API_PLAN=pro|demo`, `SOLANA_RPC_URL`.

## How the CoinGecko API is used

| Endpoint | Used for |
|---|---|
| `GET /companies/public_treasury/{coin_id}` | which companies hold SOL / ETH / BTC, holdings, entry value, current value |
| `GET /entities/list?entity_type=company` | symbol → entity id mapping |
| `GET /public_treasury/{entity_id}` | per-company **mNAV**, total treasury value, per-coin holding & entry value |
| `GET /coins/solana/market_chart` | 90-day SOL price for the cost-basis chart |
| `GET /onchain/simple/networks/solana/token_price/{wSOL}` (keyed) / GeckoTerminal equivalent (keyless) | on-chain DEX price cross-check vs the treasury-implied spot |

The data *is* the product: every metric on screen derives from these payloads. CoinGecko attribution is shown on the page and in the footer of the method section.

## How Solana is used

* **Solana-first lens**: SOL treasuries are the default view and the headline story (who holds SOL, at what cost, how fragile).
* **Solana mainnet JSON-RPC** (`getSupply`, `getEpochInfo`): live on-chain circulating supply, used to compute what share of SOL is parked in public-company treasuries (3.17 %).
* **On-chain DEX price** for wSOL (`So111…112`) is compared with the treasury-implied spot (−32 bps at snapshot time) as a data-integrity check.
* Honest limit: it reads Solana, it does not (yet) ask the user to connect a wallet or sign anything.

## Method (short)

`avg_cost = entry_value / coins` (only if CoinGecko has a non-zero entry value) · `P&L% = spot/avg_cost − 1` · `rally to breakeven = avg_cost/spot − 1`.
**Risk score 0–100** = cost basis (≤50: underwater depth, or buffer < 25 % when in profit) + mNAV (≤30: mNAV < 1, full at ≤ 0.5) + opacity (20 when cost basis is undisclosed). Tiers: Low < 15 ≤ Moderate < 35 ≤ Elevated < 55 ≤ High < 75 ≤ Critical. It is a heuristic for triage, **not investment advice**.
Stress test: coin value and P&L re-price; each company's reported mNAV is held constant (no invented equity beta).

## Known limitations

* Holdings and entry values are company-reported and aggregated by CoinGecko; they can lag on-chain reality and some entities mix several assets (mNAV ≫ 5 usually means crypto is a small part of a bigger business).
* Cost basis is missing for most holders; the app shows "n/d" rather than guessing.
* Keyless public API is rate-limited, so `build` paces itself (~2 s/request) and retries on 429.
* ETH/BTC are limited to the top 15 holders by value to keep the build fast.

## Layout

```
treasurywatch/   cg.py (API client) · solana_rpc.py · analytics.py (pure metrics) · build.py
site/            index.html · app.js · model.js (shared pure model) · style.css · data/snapshot.json
tests/           unit tests + Python↔JS parity test
docs/            screenshots, demo_preview_silent.mp4, raw_cache.json (exact API payloads of the snapshot)
```

Data provided by [CoinGecko API](https://www.coingecko.com/en/api). MIT licensed.
