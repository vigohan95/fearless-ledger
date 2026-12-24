# Junie evidence run #2 — task specification

Project: Fearless Ledger (Cloud9 x JetBrains hackathon, Category 2).
Working directory: the project root (this file lives in
`evidence/junie-run-02/TASK.md`).

## Context

IntelliJ inspect (`evidence/inspect-01/`) flagged
`HtmlFormInputWithoutLabel` (3 problems) and `HtmlUnknownAttribute`
(5 problems) in the web UI. Fix the accessibility findings properly —
this is a real improvement, not a suppression.

## Task

1. In `web/build_web.py`'s HTML template, give every form control an
   accessible name: the team `<select>` elements, the pool filter
   `<input>`, score stepper buttons, and the format/side toggles.
   Use `<label for=...>` or `aria-label` as appropriate; keep the
   visual layout unchanged.
2. In `web/app.js`, add `aria-pressed` state to the Fearless-pool
   chips (toggled with the `used` class) and `aria-label`s to the
   curve `<select>` generated in `curveSVG`.
3. Fix the `HtmlUnknownAttribute` findings if they are real typos;
   if an attribute is intentional, leave it and note why in your
   final summary.
4. Extend `web/smoke_test.js` with two checks: pool chips carry
   `aria-pressed`, and the curve select carries an `aria-label`.

## Done criteria

- `nice -n 15 python3 web/build_web.py` succeeds.
- `nice -n 15 node web/smoke_test.js` prints `SMOKE OK` including
  the two new checks.
- `nice -n 15 python3 engine/test_parity.py` still prints
  `PARITY OK` (engine untouched).
- Do not modify engine or data files.
