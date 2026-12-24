#!/usr/bin/env python3
"""Validate shipped aggregates against the upstream GRID sample.

Aggregates are the only data shipped, so their counts and references must
close against the upstream sample and remain internally consistent.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROLES = {"top", "jungle", "mid", "adc", "support"}
failures = 0


def check(label: str, passed: bool, detail: str = "") -> None:
    global failures
    status = "PASS" if passed else "FAIL"
    print(f"{status} {label}" + (f": {detail}" if detail else ""))
    if not passed:
        failures += 1


def main() -> int:
    with (ROOT / "data" / "aggregates.json").open(encoding="utf-8") as f:
        aggregates = json.load(f)
    with (ROOT.parent / "sample-aggregate.json").open(encoding="utf-8") as f:
        sample = json.load(f)

    champions = aggregates["champions"]
    source_champions = sample["champions"]
    champions_by_name = {champion["name"]: champion for champion in champions}
    source_by_name = {champion["name"]: champion for champion in source_champions}
    check(
        "champion count matches sample",
        len(champions) == sample["champions_total"],
        f"exported={len(champions)}, sample={sample['champions_total']}",
    )

    stat_fields = ("picks", "bans", "pick_wins")
    stat_mismatches = [
        name for name in champions_by_name.keys() | source_by_name.keys()
        if name not in champions_by_name
        or name not in source_by_name
        or any(champions_by_name[name].get(field) != source_by_name[name].get(field)
               for field in stat_fields)
    ]
    check(
        "champion picks, bans, and pick wins match sample",
        not stat_mismatches and len(champions_by_name) == len(champions),
        f"mismatched={len(stat_mismatches)}",
    )

    games_used = aggregates["meta"]["games_used"]
    expected_picks = sample["summary"]["event_counts_crosscheck"][
        "draft_action_types_from_final_state"]["pick"]
    total_picks = sum(champion["picks"] for champion in champions)
    check(
        "total picks match sample draft-action crosscheck",
        total_picks == expected_picks,
        f"exported={total_picks}, sample={expected_picks}, games={games_used}",
    )

    player_keys = {
        (player["name"], player["role"])
        for player in aggregates["players"]
    }
    roster_issues = []
    for team in aggregates["teams"]:
        roster = team["roster"]
        if not ROLES <= roster.keys():
            roster_issues.append(f"{team['name']}: missing roles")
            continue
        for role in ROLES:
            player_name = roster[role].get("player")
            if not player_name or (player_name, role) not in player_keys:
                roster_issues.append(f"{team['name']}/{role}: invalid player")
    check("team rosters contain five matching role players", not roster_issues,
          f"issues={len(roster_issues)}")

    champion_names = set(champions_by_name)
    missing_pool_champions = [
        f"{player['name']}/{entry['champion']}"
        for player in aggregates["players"] for entry in player["pool"]
        if entry["champion"] not in champion_names
    ]
    check("player pool champions exist", not missing_pool_champions,
          f"missing={len(missing_pool_champions)}")

    role_issues = []
    for champion in champions:
        shares = champion["roles"]
        # Shares are rounded to 3 decimals; allow up to 0.005 accumulated rounding.
        if sum(role["share"] for role in shares.values()) > 1.0 + 0.005:
            role_issues.append(f"{champion['name']}: shares exceed 1")
        if any(role["games"] > champion["role_games_total"]
               for role in shares.values()):
            role_issues.append(f"{champion['name']}: role games exceed total")
    check("champion role shares and games are bounded", not role_issues,
          f"issues={len(role_issues)}")

    purity = aggregates["meta"]["role_inference"][
        "player_role_purity_champion_only_assignment"]
    check("champion-only player role purity is at least 0.95", purity >= 0.95,
          f"purity={purity}")

    series_games = sum(int(length) * count
                       for length, count in aggregates["series_length_counts"].items())
    check("series lengths account for all games", series_games == games_used,
          f"series_games={series_games}, games={games_used}")

    if failures:
        print(f"VALIDATION FAILED: {failures} checks")
        return 1
    print("VALIDATION OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())