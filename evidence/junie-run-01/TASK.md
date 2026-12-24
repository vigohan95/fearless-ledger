# Junie evidence run #1 — task specification

Project: Fearless Ledger (Cloud9 x JetBrains hackathon, Category 2).
Working directory: the project root (this file lives in
`evidence/junie-run-01/TASK.md`).

## Task

Implement `data/validate_aggregates.py`, a standalone validation script
for `data/aggregates.json`, then run it and make sure it passes.

The script must:

1. Load `data/aggregates.json` and
   `../sample-aggregate.json` (the upstream GRID aggregate).
2. Check, printing one `PASS`/`FAIL` line per check and exiting
   non-zero on any failure:
   - champion count matches `champions_total` in the sample aggregate;
   - every champion's picks/bans/pick_wins equal the sample aggregate;
   - total picks across champions equals 10 × games used
     (`meta.games_used`), allowing the sample's documented
     draft-action crosscheck tolerance of the 13 games with ≠20 draft
     actions — compute the expected total from the sample aggregate's
     `summary.event_counts_crosscheck.draft_action_types_from_final_state.pick`
     instead of assuming;
   - every team's roster has all five roles filled, and each roster
     player exists in the players list with the same role;
   - every player's pool champion exists in the champions list;
   - for every champion, role shares in `roles` sum to ≤ 1.0 and each
     role's games ≤ `role_games_total`;
   - `meta.role_inference.player_role_purity_champion_only_assignment`
     is ≥ 0.95;
   - series length counts sum to the number of distinct series
     implied by games used (sum of length × count == games_used).
3. Print a final summary line `VALIDATION OK` or
   `VALIDATION FAILED: <n> checks`.
4. Use only the Python standard library. Keep the script under
   ~150 lines, with a short docstring explaining what it validates
   and why (aggregates are the only data shipped; they must close
   against the upstream sample).

## Done criteria

- `nice -n 15 python3 data/validate_aggregates.py` exits 0 and prints
  `VALIDATION OK`.
- Do not modify any other file.
