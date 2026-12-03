(async function () {
  const { shock, cohort, fmtUsd, fmtPct } = TW;
  const $ = (id) => document.getElementById(id);
  const snap = await (await fetch("data/snapshot.json", { cache: "no-store" })).json();
  const state = { coin: "solana", pct: 0, sort: "risk_score", dir: -1 };
  const LABEL = { solana: "SOL", ethereum: "ETH", bitcoin: "BTC" };
  // deep links: ?coin=ethereum&shock=-30
  const q = new URLSearchParams(location.search);
  if (snap.assets[q.get("coin")]) state.coin = q.get("coin");
  if (q.get("shock") !== null && !Number.isNaN(+q.get("shock"))) {
    state.pct = Math.max(-0.8, Math.min(2, +q.get("shock") / 100)); $("shock").value = Math.round(state.pct * 100);
  }

  const price = (n) => (n >= 1000 ? "$" + Math.round(n).toLocaleString() : "$" + n.toFixed(2));
  const cls = (n) => (n === null || n === undefined ? "mut" : n >= 0 ? "pos" : "neg");

  $("meta").textContent = `Snapshot ${new Date(snap.generated_at).toUTCString()} · ${snap.source}`;
  $("tabs").innerHTML = Object.keys(snap.assets).map((c) =>
    `<button role="tab" data-c="${c}" aria-selected="${c === state.coin}">${LABEL[c]}</button>`).join("");
  $("tabs").addEventListener("click", (e) => {
    const c = e.target.dataset && e.target.dataset.c; if (!c) return;
    state.coin = c;
    [...$("tabs").children].forEach((b) => b.setAttribute("aria-selected", b.dataset.c === c));
    render();
  });
  $("shock").addEventListener("input", (e) => { state.pct = +e.target.value / 100; render(); });

  function kpis(a, spot) {
    const c = cohort(a.records, state.pct);
    const card = (l, v, s, k = "") => `<div class="kpi"><div class="l">${l}</div><div class="v ${k}">${v}</div><div class="s">${s}</div></div>`;
    $("kpis").innerHTML =
      card(`${a.label} price (scenario)`, price(spot), state.pct ? `${fmtPct(state.pct, 0)} vs ${price(a.spot)} today` : "spot today") +
      card("Underwater (disclosed cost)", `${c.underwater_n} / ${c.disclosed_cost_n}`, `${a.records.length - c.disclosed_cost_n} undisclosed`, c.underwater_n ? "neg" : "pos") +
      card("Unrealized P&L (disclosed)", fmtUsd(c.unrealized_pnl_usd), fmtPct(c.unrealized_pnl_pct), cls(c.unrealized_pnl_usd)) +
      card("Below NAV (mNAV < 1)", `${c.below_nav_n} / ${a.records.length}`, "equity valued below treasury", c.below_nav_n ? "neg" : "pos") +
      card("Value held (analysed)", fmtUsd(c.total_value_usd), `${a.records.length} of ${a.companies_listed_by_coingecko} listed companies`);
    $("shockOut").textContent = `${LABEL[state.coin]} ${fmtPct(state.pct, 0)} → ${price(spot)}`;
  }

  function ladder(a, spot) {
    const rows = a.records.filter((r) => r.avg_cost).sort((x, y) => x.avg_cost - y.avg_cost);
    if (!rows.length) { $("ladder").innerHTML = '<p class="mut">No company discloses a cost basis for this asset.</p>'; return; }
    const W = 1040, rh = 26, L = 190, R = 50, T = 24, H = T + rows.length * rh + 28;
    const xs = rows.map((r) => r.avg_cost).concat([spot, a.spot]);
    const max = Math.max(...xs) * 1.08, min = Math.min(...xs, 0);
    const X = (v) => L + ((v - min) / (max - min)) * (W - L - R);
    let s = `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Breakeven ladder">`;
    for (let i = 0; i <= 5; i++) {
      const v = min + ((max - min) * i) / 5;
      s += `<line x1="${X(v)}" x2="${X(v)}" y1="${T - 8}" y2="${H - 22}" stroke="#212b3f"/><text x="${X(v)}" y="${H - 6}" text-anchor="middle">${price(v)}</text>`;
    }
    rows.forEach((r, i) => {
      const y = T + i * rh + rh / 2, under = spot < r.avg_cost;
      s += `<text class="lab" x="${L - 10}" y="${y + 4}" text-anchor="end">${r.name.slice(0, 24)}</text>` +
        `<line x1="${X(Math.min(spot, r.avg_cost))}" x2="${X(Math.max(spot, r.avg_cost))}" y1="${y}" y2="${y}" stroke="${under ? "#ff5d73" : "#2fd18b"}" stroke-width="3" opacity=".55"/>` +
        `<circle cx="${X(r.avg_cost)}" cy="${y}" r="6" fill="${under ? "#ff5d73" : "#2fd18b"}"><title>${r.name}: avg cost ${price(r.avg_cost)}, spot ${price(spot)}</title></circle>`;
    });
    s += `<line x1="${X(spot)}" x2="${X(spot)}" y1="${T - 12}" y2="${H - 22}" stroke="#9b6bff" stroke-width="2"/>` +
      `<text x="${X(spot)}" y="${T - 14}" text-anchor="middle" style="fill:#9b6bff;font-weight:600">${LABEL[state.coin]} ${price(spot)}</text></svg>`;
    $("ladder").innerHTML = s;
  }

  function hist(a) {
    $("histCard").style.display = state.coin === "solana" ? "" : "none";
    if (state.coin !== "solana") return;
    const pts = snap.sol_history, W = 1040, H = 260, L = 56, R = 120, T = 14, B = 28;
    const costs = a.records.filter((r) => r.avg_cost).map((r) => r.avg_cost);
    const wac = a.weighted_avg_cost;
    const all = pts.map((p) => p[1]).concat(costs);
    const lo = Math.min(...all) * 0.92, hi = Math.max(...all) * 1.06;
    const t0 = pts[0][0], t1 = pts[pts.length - 1][0];
    const X = (t) => L + ((t - t0) / (t1 - t0)) * (W - L - R), Y = (v) => H - B - ((v - lo) / (hi - lo)) * (H - B - T);
    let s = `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="SOL price history">`;
    for (let i = 0; i <= 4; i++) { const v = lo + ((hi - lo) * i) / 4; s += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="#212b3f"/><text x="${L - 6}" y="${Y(v) + 4}" text-anchor="end">${price(v)}</text>`; }
    s += `<polyline fill="none" stroke="#9b6bff" stroke-width="2" points="${pts.map((p) => X(p[0]) + "," + Y(p[1])).join(" ")}"/>`;
    const line = (v, c, label) => `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="${c}" stroke-dasharray="6 4"/><text x="${W - R + 6}" y="${Y(v) + 4}" style="fill:${c}">${label} ${price(v)}</text>`;
    if (wac) s += line(wac, "#ffb84d", "wtd cost");
    if (costs.length) { s += line(Math.min(...costs), "#2fd18b", "low"); s += line(Math.max(...costs), "#ff5d73", "high"); }
    [0, Math.floor(pts.length / 2), pts.length - 1].forEach((i) => { s += `<text x="${X(pts[i][0])}" y="${H - 8}" text-anchor="middle">${new Date(pts[i][0]).toISOString().slice(0, 10)}</text>`; });
    $("hist").innerHTML = s + "</svg>";
  }

  const COLS = [
    ["name", "Company"], ["value_usd", "Value"], ["amount", "Coins"], ["avg_cost", "Avg cost"],
    ["pnl_pct", "P&L"], ["breakeven_rally", "Rally to B/E"], ["m_nav", "mNAV"], ["risk_score", "Risk"],
  ];
  function table(a, pct) {
    const rows = a.records.map((r) => ({ ...r, ...shock(r, pct), breakeven_rally: null, _r: r }));
    rows.forEach((x) => {
      const r = x._r; x.avg_cost = r.avg_cost; x.amount = r.amount; x.name = r.name;
      x.breakeven_rally = r.avg_cost ? Math.max(r.avg_cost / x.spot - 1, 0) : null;
      x.risk_score = r.risk_score; x.risk_tier = r.risk_tier;
    });
    const k = state.sort;
    rows.sort((p, q) => {
      const a1 = p[k], b1 = q[k];
      if (a1 === null || a1 === undefined) return 1;
      if (b1 === null || b1 === undefined) return -1;
      return (typeof a1 === "string" ? a1.localeCompare(b1) : a1 - b1) * state.dir;
    });
    $("tbl").innerHTML = `<thead><tr>${COLS.map(([c, l]) => `<th data-k="${c}">${l}${state.sort === c ? (state.dir > 0 ? " ▲" : " ▼") : ""}</th>`).join("")}</tr></thead><tbody>` +
      rows.map((x) => `<tr><td><b>${x.name}</b> <span class="mut">${x.symbol}</span></td><td>${fmtUsd(x.value_usd)}</td><td>${Math.round(x.amount).toLocaleString()}</td>` +
        `<td>${x.avg_cost ? price(x.avg_cost) : '<span class="mut">n/d</span>'}</td><td class="${cls(x.pnl_pct)}">${fmtPct(x.pnl_pct)}</td>` +
        `<td>${x.breakeven_rally === null ? '<span class="mut">n/d</span>' : fmtPct(x.breakeven_rally, 0)}</td>` +
        `<td class="${x.m_nav !== null && x.m_nav < 1 ? "neg" : ""}">${x.m_nav === null ? "n/d" : x.m_nav.toFixed(2)}</td>` +
        `<td><span class="bar"><i style="width:${x.risk_score}%"></i></span><span class="tier t-${x.risk_tier}" title="cost ${x._r.risk_parts.cost_basis} · mNAV ${x._r.risk_parts.mnav} · opacity ${x._r.risk_parts.opacity}">${x.risk_score} ${x.risk_tier}</span></td></tr>`).join("") + "</tbody>";
  }
  $("tbl").addEventListener("click", (e) => {
    const k = e.target.closest("th") && e.target.closest("th").dataset.k; if (!k) return;
    state.dir = state.sort === k ? -state.dir : -1; state.sort = k; render();
  });

  function chain() {
    $("chainCard").style.display = state.coin === "solana" ? "" : "none";
    const c = snap.onchain;
    if (!c) { $("chain").innerHTML = '<p class="mut">Solana RPC was unavailable when this snapshot was built.</p>'; return; }
    const card = (l, v, s) => `<div class="kpi"><div class="l">${l}</div><div class="v">${v}</div><div class="s">${s}</div></div>`;
    $("chain").innerHTML =
      card("Circulating SOL (on-chain)", (c.circulating_supply_sol / 1e6).toFixed(1) + "M", `getSupply @ slot ${c.slot.toLocaleString()}`) +
      card("Held by tracked companies", (c.treasury_held_sol / 1e6).toFixed(2) + "M", "sum of reported holdings") +
      card("Share of circulating supply", (c.treasury_pct_of_circulating * 100).toFixed(2) + "%", "treasury cos. ÷ on-chain circulating") +
      (c.dex_price_usd ? card("On-chain DEX price (SOL)", price(c.dex_price_usd), `vs CoinGecko treasury spot ${price(c.cg_spot_usd)} (${c.dex_vs_cg_bps >= 0 ? "+" : ""}${c.dex_vs_cg_bps.toFixed(0)} bps)`) : "") +
      card("Epoch", c.epoch.toLocaleString(), `slot ${c.epoch_slot_index.toLocaleString()} of ${c.slots_in_epoch.toLocaleString()}`);
  }

  function scen(a) {
    const rows = a.scenarios;
    $("scen").innerHTML = "<thead><tr><th>Price move</th><th>Underwater</th><th>Unrealized P&L (disclosed)</th></tr></thead><tbody>" +
      rows.map((r) => `<tr><td>${fmtPct(r.shock, 0)} → ${price(a.spot * (1 + r.shock))}</td><td>${r.underwater_n} / ${r.disclosed_cost_n}</td>` +
        `<td class="${cls(r.unrealized_pnl_usd)}">${fmtUsd(r.unrealized_pnl_usd)} (${fmtPct(r.unrealized_pnl_pct)})</td></tr>`).join("") + "</tbody>";
  }

  function render() {
    const a = snap.assets[state.coin], spot = a.spot * (1 + state.pct);
    kpis(a, spot); ladder(a, spot); hist(a); table(a, state.pct); chain(); scen(a);
  }
  render();
})();
