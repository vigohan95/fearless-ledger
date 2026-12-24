#!/bin/bash
# Run Junie evidence runs 1 -> 2 -> 3 in sequence. Run 1 performs the
# account login if needed (browser round-trip); runs 2-3 reuse the
# persisted login in ~/.junie. Stops if a run does not reach task-done.
set -u
cd /home/hatch/workspace/cloud9-jetbrains/fearless-ledger
for n in 1 2 3; do
  echo "=== Junie evidence run #$n ==="
  rm -f "evidence/junie-run-0$n/auth-url.txt" "evidence/junie-run-0$n/code.txt"
  nice -n 15 python3 evidence/junie_task.py "$n"
  status=$(cat "evidence/junie-run-0$n/status.txt" 2>/dev/null || echo missing)
  echo "run #$n status: $status"
  if [ "$status" != "task-done" ]; then
    echo "STOP: run #$n did not complete"
    exit 1
  fi
done
echo "ALL JUNIE RUNS DONE"
