#!/usr/bin/env python3
"""Build the single-file Fearless Ledger web app (web/index.html).

Inlines: style.css, aggregates.json, engine.js, app.js.
Run: nice -n 15 python3 web/build_web.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fearless Ledger — Fearless series draft planning</title>
<style>
__CSS__
</style>
</head>
<body>
<header class="hero">
  <h1>FEARLESS <span class="ledger">LEDGER</span></h1>
  <p>Series draft planning for Fearless play. Every pick is priced as an
  asset: value this game minus the future value it destroys — then the
  whole remaining series is searched, both teams drafting, to maximize
  series win probability. Built on the official GRID dataset
  (745 series / 1697 games, aggregates only).</p>
  <div class="stat-strip">
    <span><strong>1,697</strong> games</span>
    <span><strong>44</strong> teams</span>
    <span><strong>156</strong> champions</span>
    <span><strong>280</strong> players</span>
    <span><strong>0</strong> repeat picks in 556 multi-game series</span>
    <span><strong>98.6%</strong> role-inference purity</span>
  </div>
  <div class="how-strip">
    <span><strong>1 · Price</strong> — every pick = value now − future
      value destroyed (exact pool-allocation DP)</span>
    <span><strong>2 · Search</strong> — expectimax over the remaining
      series, both teams drafting each game</span>
    <span><strong>3 · Advise</strong> — spend/hold calls, ban targets,
      and comfort-pool collapse warnings</span>
  </div>
</header>
<main>
  <section class="panel">
    <div class="controls">
      <label>Our team <select id="our-team" aria-label="Our team"></select></label>
      <label>Opponent <select id="opp-team" aria-label="Opponent"></select></label>
      <label>Format
        <span>
          <button class="fmt" data-format="3" aria-label="Best of 3 games">Bo3</button>
          <button class="fmt" data-format="5" aria-label="Best of 5 games">Bo5</button>
        </span>
      </label>
      <label>Score (us – opp)
        <span class="score">
          <button id="us-minus" aria-label="Decrease our score">−</button><span id="score-us">0</span>
          <button id="us-plus" aria-label="Increase our score">+</button> –
          <button id="opp-minus" aria-label="Decrease opponent score">−</button><span id="score-opp">0</span>
          <button id="opp-plus" aria-label="Increase opponent score">+</button>
        </span>
      </label>
      <label>Next game side
        <button class="toggle" id="side-toggle">Blue side next</button>
      </label>
      <button id="plan-btn">Plan series</button>
    </div>
    <div style="margin-top:14px">
      <label style="color:var(--muted);font-size:13px">Fearless pool —
        champions already picked this series (click to toggle)</label>
      <div style="display:flex;gap:8px;margin-top:6px">
        <input type="text" id="pool-filter" aria-label="Filter champions in Fearless pool" placeholder="Filter champions…">
        <button class="toggle" id="pool-clear">Clear pool</button>
        <span class="hint" id="pool-count"></span>
      </div>
      <div id="pool-grid"></div>
    </div>
  </section>

  <section class="panel"><div id="headline"></div>
    <div id="trajectory"></div></section>
  <section class="panel"><h2>Series plan</h2><div id="games"></div></section>
  <section class="panel"><div id="advice"></div></section>
  <section class="panel"><div id="curve"></div></section>
  <section class="panel"><div id="risk"></div></section>
</main>
<footer>
  <h3>Model boundaries (honest list)</h3>
  <ul>
    <li>Strength is a shrunk win-rate edge, not a causal effect;
      player–champion rates confound team strength.</li>
    <li>No lane-matchup/counterpick modeling — per-matchup samples in
      the dataset are too thin to price counters honestly.</li>
    <li>Draft order is simplified to scarcity-ordered role picks with
      simultaneous ban sets; real drafts are sequential.</li>
    <li>Roles are inferred from roster constraints (98.6% player-role
      purity under champion-only assignment), not official labels.</li>
    <li>No patch weighting: strengths are 2025–2026 era averages.</li>
    <li>Every formula is specified in docs/MODEL.md; the JS engine is
      parity-tested against the Python reference.</li>
  </ul>
  <p>Data: GRID official starter dataset, aggregates only — no raw data
  is redistributed. Fearless Ledger is a fan-made analytics tool for
  the Cloud9 × JetBrains hackathon, not affiliated with Riot Games.</p>
</footer>
<script>
window.__AGGREGATES__ = __DATA__;
</script>
<script>
__ENGINE__
</script>
<script>
__APP__
</script>
</body>
</html>
"""


def main():
    html = (TEMPLATE
            .replace("__CSS__", (WEB / "style.css").read_text())
            .replace("__DATA__",
                     (ROOT / "data" / "aggregates.json").read_text())
            .replace("__ENGINE__",
                     (ROOT / "engine" / "engine.js").read_text())
            .replace("__APP__", (WEB / "app.js").read_text()))
    out = WEB / "index.html"
    out.write_text(html)
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
