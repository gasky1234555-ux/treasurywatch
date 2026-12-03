# Superteam Earn submission — Long Tail: Analytics, Data & Media with Coingecko Data

Listing: https://superteam.fun/earn/listing/long-tail-analytics-data-and-media-with-coingecko-data
Deadline: 2026-12-15 23:59:59 UTC = **2026-12-16 07:59 (UTC+8)**. Winners announced 2026-12-22 12:00 UTC.
Prize: 1st $3,000 USDC (+API Lite plan), 2nd $2,000, 3rd $1,250 (+plans); 4th/5th = API Analyst plan (no cash).

## Form answers (copy/paste)

1. **Public GitHub repository** — https://github.com/gasky1234555-ux/treasurywatch
2. **Demo video (≤3 min)** — still needs a public YouTube/Loom/X upload (script: DEMO_SCRIPT.md; preview reel: `docs/demo_preview_silent.mp4`)
3. **Project name and one-line pitch** — *TreasuryWatch — a live risk monitor that shows which listed companies holding SOL/ETH/BTC are underwater on cost basis, trade below NAV, or hide their cost entirely, with a drag-to-stress price-shock test.*
4. **What role does Coingecko API play in your project?** — *It is the data layer: `/companies/public_treasury/{coin}` and `/public_treasury/{entity}` supply every company's holdings, entry value, current value and mNAV; `/entities/list` maps tickers to entities; `/coins/solana/market_chart` draws the 90-day price vs cost-basis chart; the on-chain token-price endpoint cross-checks SOL's DEX price. Every number on screen derives from these payloads (snapshot in docs/raw_cache.json); CoinGecko is attributed on the page.*
5. **How does your project use Solana?** — *SOL treasuries are the primary lens (22 listed companies, 18.8M SOL). Solana mainnet JSON-RPC (`getSupply`, `getEpochInfo`) provides the live on-chain circulating supply, so we can report that public-company treasuries hold 3.17 % of circulating SOL, and the on-chain wSOL DEX price is compared against the treasury-implied spot as an integrity check. No wallet connection or signing yet.*
6. **Team members' X handles** — [@benhe_ai](https://x.com/benhe_ai)
7. **Feedback on building with Coingecko API (optional)** — *Great breadth in the treasury endpoints. Missing: cost basis for most entities (null/0 for 14 of 22 SOL holders), and a `symbol`→`id` lookup on the list endpoint would save a call per company.*

**Live demo:** https://treasurywatch-sol.surge.sh

## README requirements checklist (from the listing)
- [x] README with setup steps + `.env.example` (no keys) — README.md, .env.example
- [x] "How Coingecko API is used" section
- [x] "How Solana is used" section
- [x] 2–4 screenshots — docs/screenshots/ (01–05)
- [x] Coingecko attribution shown where data is displayed
- [x] Built in window (code written 2026-12-04; nothing pre-existing)
- [x] Public GitHub repo URL — https://github.com/gasky1234555-ux/treasurywatch
- [x] Live demo URL — https://treasurywatch-sol.surge.sh
- [ ] Demo video ≤3 min, publicly viewable — **needs recording/upload**
- [ ] (Optional) claim complimentary Analyst key via the access form by **2026-12-12 23:59 UTC (= Dec 13 07:59 UTC+8)** and rebuild with it; project works keyless as-is
- [ ] (Optional) "build in public" X post tagging @coingecko_api and @superteam
