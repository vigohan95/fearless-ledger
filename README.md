# Fearless Ledger

**Series draft planning for Fearless-format League of Legends.**

Single-game draft tools price a pick by this game's strength. In
Fearless, every champion picked is gone for the rest of the series —
so Fearless Ledger prices each pick as an asset allocation: value
this game minus the future value it destroys, then searches the whole
remaining series (both teams drafting) to maximize series win
probability. It also flags comfort-pool collapse risk before it
happens: in the GRID dataset, first-ever picks rise from 4.2% of
game-1 picks to 30.0% by game 5.

Built for the Cloud9 × JetBrains hackathon (Category 2 — LoL macro /
draft). Data: the official GRID starter dataset (745 series / 1697
games), aggregates only — no raw data is redistributed.

## Quick start

Open `web/index.html` in any browser (single file, works offline).
Pick two teams, set the series state (format, score, side, Fearless
pool), and hit **Plan series**.

## How it works

- **Data layer** (`data/build_data.py`): infers champion roles from
  roster constraints (98.6% player-role purity under champion-only
  assignment), derives real player comfort pools and team rosters
  from per-game GRID rosters, and emits `data/aggregates.json`.
- **Engine** (`engine/engine.py`, JS port `engine/engine.js`):
  Bayesian-shrunk champion/role strengths, player–champion comfort
  deltas scaled by empirical comfort scarcity, a per-player
  pool-allocation DP that prices the future loss of spending a pick,
  per-game draft simulation (bans + scarcity-ordered role picks), and
  expectimax search over the remaining games. Outputs the optimal
  per-game policy (λ), series win probability, the planning edge over
  single-game greedy, opportunity-cost curves, and collapse warnings.
- **Model spec**: every formula and its honest boundaries are in
  `docs/MODEL.md`. The JS engine is parity-tested against the Python
  reference (`engine/test_parity.py`); the Python suite
  (`engine/test_engine.py`) covers data integrity, the Fearless
  invariant, search dominance, and determinism.

## JetBrains evidence

Junie (JetBrains AI agent) performed real coding tasks on this
codebase; session records live in `evidence/`. IntelliJ IDEA format /
inspect artifacts (`.idea/`) are committed with the project.

## Performance

The JS engine plans a full Bo5 series 2.7× faster than the first
implementation (same-host A/B in `engine/bench.js`: 2.13 s → 0.78 s
cold, 0.70 s → 0.21 s warm on a fast host; absolute times vary with
host CPU): the pool-allocation DP runs over bitmasks, used-set
signatures are cached, and game simulations are memoized across the
expectimax search. Optimizations preserve exact arithmetic order —
parity with the Python reference is unchanged.

## Web UI

`web/index.html` shows the series trajectory (per-game win bars +
series-probability line on the modal path), per-game draft cards with
projected W/L and draft-value share, spend/hold pick advice with ban
targets, opportunity-cost curves, and comfort-pool depth bars with
collapse warnings. `web/smoke_test.js` renders the full UI under a
DOM stub and asserts every section.

## Rebuild

```bash
nice -n 15 python3 data/build_data.py     # aggregates from GRID meta
nice -n 15 python3 engine/test_engine.py  # engine tests
nice -n 15 python3 engine/test_parity.py  # Python<->JS parity
nice -n 15 python3 web/build_web.py       # single-file web app
```

## Boundaries

Strength is a shrunk win-rate edge, not a causal effect. No
lane-matchup modeling (per-matchup samples too thin), draft order
simplified, roles inferred not official, no patch weighting. Full
list in `docs/MODEL.md`.

*Fearless Ledger is a fan-made analytics tool, not affiliated with
Riot Games.*
