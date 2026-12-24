# Junie evidence run #3 — task specification

Project: Fearless Ledger (Cloud9 x JetBrains hackathon, Category 2).
Working directory: the project root (this file lives in
`evidence/junie-run-03/TASK.md`).

## Task

Extend `engine/test_engine.py` with edge-case tests for series
states the current suite does not cover. Add at least these tests,
following the file's existing style (plain asserts, `PASS` lines,
final `ALL TESTS PASS`):

1. **Game-5 decider**: Bo5 at score 2–2 — plan has exactly 1 game,
   series probability equals that game's win probability (within
   rounding), and planning edge is 0 (no future to protect).
2. **Pool exhaustion**: Bo5 at 2–2 with a Fearless pool containing
   every champion except 12 — planning still returns legal picks
   (5 distinct per team, none from the used pool).
3. **Bo3 decider**: Bo3 at 1–1 — plan has exactly 1 game.
4. **Side alternation**: from `ourSideNext = "red"`, game sides
   alternate red/blue/red across a fresh Bo5 plan.
5. **Determinism under pool order**: the same used-pool passed in
   two different orders yields identical series probability and
   identical game-1 picks.

## Done criteria

- `nice -n 15 python3 engine/test_engine.py` exits 0, prints
  `ALL TESTS PASS`, and the test count is higher than before your
  change (state the before/after counts in your summary).
- `nice -n 15 python3 engine/test_parity.py` still prints
  `PARITY OK`.
- Do not modify `engine/engine.py`, `engine/engine.js`, or data
  files. If a new test exposes a real engine bug, do not fix the
  engine — report the failing case precisely in your summary and
  mark that one test as documenting current behavior.
