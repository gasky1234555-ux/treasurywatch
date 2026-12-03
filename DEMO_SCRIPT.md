# 3-minute demo script (record screen + voice; upload to YouTube/Loom/X, public link)

Open the deployed site (or `python3 -m http.server -d site 8000`). Keep it under 3:00.

**0:00–0:20 — Hook.** "Dozens of listed companies bought SOL, ETH and BTC and told investors it's a strategy. TreasuryWatch asks one question: who is underwater, and how fragile are they? Data: CoinGecko's public-treasury API plus Solana mainnet RPC."

**0:20–0:55 — Headline (SOL tab).** Point at KPI cards. "Of the companies that disclose cost, 8 of 8 are underwater: spot $67 versus a weighted cost of $171. Aggregate unrealized loss ≈ $567M, −60%. 14 of 22 holders disclose no cost at all — including the biggest, Forward Industries."

**0:55–1:30 — Breakeven ladder + 90-day chart.** "Each dot is a company's average cost. Solana Company needs +227 % just to break even." Hover a dot to show the tooltip. Scroll to the chart: "SOL has fallen below even the cheapest disclosed cost basis."

**1:30–2:10 — Stress test.** Drag the slider to +100 %: "Even if SOL doubles, 5 of 8 are still underwater." Drag to −50 %: "Losses widen to −80 % of cost." Mention: "mNAV is held at the reported level; I don't invent an equity beta."

**2:10–2:35 — Table + risk score.** Click the Risk header. Hover a tier badge to show cost / mNAV / opacity components. "Opacity is penalised: not disclosing cost is itself a risk signal."

**2:35–2:55 — Solana on-chain panel.** "From Solana mainnet RPC: 592.9M circulating SOL, so tracked companies hold 3.17 %. The on-chain DEX price agrees with the treasury-implied spot within ~32 bps."

**2:55–3:00 — Close.** "Open source, MIT, one command to rebuild: python -m treasurywatch.build. Thanks CoinGecko and Superteam."

(`docs/demo_preview_silent.mp4` is a 42 s captioned screenshot reel you can use as a placeholder or intro; a real screen recording is stronger.)
