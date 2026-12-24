# Fearless Ledger — build plan

Cloud9 x JetBrains hackathon, Category 2 (LoL macro / draft).
Deadline: 2027-01-12 12:00 PT. Feature freeze: 2027-01-02. Submit by 2027-01-10 PT.

## Product

**Fearless Ledger** — a series draft planner for Fearless-format play.
Single-game draft tools price a pick by this game's strength. In Fearless,
every pick is spent for the whole series, so Fearless Ledger prices each
pick as an asset allocation: value now minus the expected future value it
destroys, then searches full two-team draft sequences across the remaining
games to maximize series win probability. It also flags comfort-pool
collapse risk before it happens (empirically, first-ever picks rise from
4.2% of game-1 picks to 30.0% by game 5 in the GRID dataset).

Audience: coaches and analysts preparing a best-of series. Differentiator
vs the MCTS/heatmap entries already public in Category 2: sequence-level
planning under the Fearless constraint, with every number reproducible
from published aggregates.

## Milestones

1. **Scaffold + engine v2 + Junie evidence run #1** (2026-12-19)
   - Project scaffold, this plan, model spec.
   - Data layer: role inference + real comfort pools from GRID rosters
     (aggregates only; raw data never redistributed).
   - Engine v2 (Python reference + JS port with parity tests):
     role-filtered candidates, data-derived comfort pools, score-aware
     series-reach probabilities, two-team expectimax sequence search,
     opportunity-cost curves, collapse-risk v2. Expanded test suite.
   - Web scaffold: single-file app, functional coach flow.
   - Junie evidence run #1: Junie completes a real coding task on this
     codebase; session output retained under `evidence/`.
   - IntelliJ format run; `.idea/` started.
2. **Web app polish** (by 2026-12-27): full coach UX — team/matchup
   picker, series-state editor (score, Fearless pool, side), per-game
   pick/ban boards, opportunity-cost curves, collapse warnings,
   sequence timeline. Screenshot-grade visuals. Junie evidence runs
   #2–#3 on UI components. IntelliJ inspect (SDK registration) +
   `.idea/` completed.
   - Status 2026-12-23: web polish done (hero stat strip, series
     trajectory chart, projected W/L + draft-value bars, comfort
     depth bars; DOM smoke test 15/15 after Junie run #2). JS engine
     optimized 2.7× (bitmask pool DP, memoized search; parity
     unchanged). IntelliJ inspect done (93 warnings, 0 errors;
     `evidence/inspect-01/`). Junie evidence runs #1–#4 complete and
     independently verified (validator VALIDATION OK after run #4
     fix; accessibility fixes; engine tests 38 → 47). Milestone 1
     closed. Remaining: screenshots, GitHub repo + push, demo video
     assembly (narration + build script ready), final check.
3. **Submission package** (by 2027-01-02 freeze): GitHub repo, demo
   video (2–3 min, screen recording + English TTS + subtitles),
   Devpost page draft with judge test instructions pointing at the
   correct fields. Final verification pass; submit by 01-10 PT
   (submission action executed from the main chat).

## Constraints

- All processes `nice +15`; memory peak target < 1.5 GB (Milk Sad sweep
  has CPU priority on this VM).
- Junie heavy work inside December (Junie Lite 2026-12-31 risk line);
  trial code (AI Ultimate) expected ~2026-12-28 as backup.
- GRID license: aggregates may be submitted; raw/derived data files
  must not be redistributed. The web app embeds aggregates only.
- Numbers must be reproducible; model boundaries stated honestly in
  `docs/MODEL.md` and in the UI.

## Layout

- `data/build_data.py` — builds `data/aggregates.json` from GRID meta
  tables + `sample-aggregate.json` (role inference, comfort pools,
  team rosters, empirical curves).
- `engine/engine.py` — Python reference engine. `engine/engine.js` —
  JS port used by the web app; parity-tested.
- `engine/test_engine.py` — test suite (run at nice +15).
- `web/build_web.py` — builds single-file `web/index.html`.
- `evidence/` — JetBrains usage evidence (Junie session logs, tasks).
- `docs/MODEL.md` — model specification and honest boundaries.
