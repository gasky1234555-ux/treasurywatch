/* Pure model shared by the browser app and the node tests.
   Mirrors treasurywatch/analytics.py (shock + cohort); tests assert parity. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.TW = factory();
})(typeof self !== "undefined" ? self : this, function () {
  const clip = (x, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, x));

  function shock(rec, pct) {
    const f = 1 + pct, value = rec.value_usd * f, entry = rec.entry_usd;
    return {
      value_usd: value, spot: rec.spot * f,
      pnl_usd: entry ? value - entry : null,
      pnl_pct: entry ? value / entry - 1 : null,
      underwater: entry ? value < entry : null,
      m_nav: rec.m_nav === undefined ? null : rec.m_nav,   // held constant by design
    };
  }

  function cohort(records, pct) {
    const sh = records.map((r) => shock(r, pct));
    let underwater = 0, disclosed = 0, entry = 0, dvalue = 0, below = 0, value = 0;
    records.forEach((r, i) => {
      value += sh[i].value_usd;
      if (r.entry_usd) {
        disclosed++; entry += r.entry_usd; dvalue += sh[i].value_usd;
        if (sh[i].underwater) underwater++;
      }
      if (sh[i].m_nav !== null && sh[i].m_nav < 1) below++;
    });
    return {
      companies: records.length, total_value_usd: value, disclosed_cost_n: disclosed,
      underwater_n: underwater, disclosed_entry_usd: entry, disclosed_value_usd: dvalue,
      unrealized_pnl_usd: disclosed ? dvalue - entry : null,
      unrealized_pnl_pct: entry ? dvalue / entry - 1 : null,
      below_nav_n: below,
    };
  }

  const fmtUsd = (n, d = 1) => {
    if (n === null || n === undefined || Number.isNaN(n)) return "n/d";
    const a = Math.abs(n), s = n < 0 ? "-" : "";
    if (a >= 1e9) return `${s}$${(a / 1e9).toFixed(d)}B`;
    if (a >= 1e6) return `${s}$${(a / 1e6).toFixed(d)}M`;
    if (a >= 1e3) return `${s}$${(a / 1e3).toFixed(d)}K`;
    return `${s}$${a.toFixed(2)}`;
  };
  const fmtPct = (x, d = 1) => (x === null || x === undefined ? "n/d" : `${x >= 0 ? "+" : ""}${(x * 100).toFixed(d)}%`);

  return { shock, cohort, fmtUsd, fmtPct, clip };
});
