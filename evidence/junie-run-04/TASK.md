# Junie evidence run #4 — task specification (validator fix)

Project: Fearless Ledger (Cloud9 x JetBrains hackathon, Category 2).
Working directory: the project root (this file lives in
`evidence/junie-run-04/TASK.md`).

## Context

Run #1 implemented `data/validate_aggregates.py`, but it currently
prints `VALIDATION FAILED: 2 checks`. Diagnosis (verified against
the data):

1. Roster check fails with 12 issues. The 12 players exist in the
   players list with the correct role, but their player record's
   `team_id` is a different team (transfers: e.g. Busio, Impact,
   Inspired). The run #1 spec required "each roster player exists
   in the players list with the same role" — it did not require
   team_id equality. The validator's `(team_id, name, role)` key is
   stricter than spec.
2. Role-share check fails with 1 issue: Yasuo's role shares sum to
   1.001 because shares are rounded to 3 decimals in the
   aggregates. The bound needs a rounding tolerance.

The data is correct; the validator is wrong. Do not modify any data
file.

## Task

Fix `data/validate_aggregates.py` so it matches the run #1 spec:

1. Roster check: every team's roster has all five roles, and each
   roster player exists in the players list with the same role
   (name + role; no team_id constraint).
2. Role-share bound: sum of shares ≤ 1.0 plus a small rounding
   tolerance (justify the value in a comment, e.g. 0.005 for
   3-decimal rounding across up to 5 roles).
3. Keep every other check exactly as strict as it is now. Do not
   weaken the sample-closure checks.

## Done criteria

- `nice -n 15 python3 data/validate_aggregates.py` exits 0 and
  prints `VALIDATION OK` with all checks PASS.
- Only `data/validate_aggregates.py` is modified.
