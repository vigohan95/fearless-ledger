#!/usr/bin/env python3
"""Fearless Ledger engine v2 tests. Run: nice -n 15 python3 engine/test_engine.py"""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine import Engine, ROLES, shrunk_rate

FAILURES = []


def check(name, cond):
    print(("PASS" if cond else "FAIL"), name)
    if not cond:
        FAILURES.append(name)


eng = Engine.from_file()
data = eng.data

# --- data layer integrity -------------------------------------------
check("1697 games used", data["meta"]["games_used"] == 1697)
check("156 champions", len(data["champions"]) == 156)
check("44 teams", len(data["teams"]) == 44)
check("role purity (champion-only) >= 0.95",
      data["meta"]["role_inference"]
      ["player_role_purity_champion_only_assignment"] >= 0.95)
check("fearless: zero repeat picks in source data",
      data["meta"]["fearless_check"]["repeat_picks_total"] == 0)

c9 = eng.teams["Cloud9 Kia"]["roster"]
check("C9 roster derived correctly",
      c9["top"]["player"] == "Thanatos" and c9["jungle"]["player"] == "Blaber"
      and c9["support"]["player"] == "Vulcan")

# Comfort pool spot-check against raw rosters (recomputed independently).
games = {}
with open(Path(__file__).parent.parent.parent / "data" / "meta" / "games.csv",
          newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        if r["title"] == "lol" and r["finished"] == "True" \
                and r["session_valid"] == "True":
            games[(r["series_id"], int(r["game_number"]))] = \
                r["winner_team_id"]
pc = defaultdict(lambda: [0, 0])
team_rows = defaultdict(list)
with open(Path(__file__).parent.parent.parent / "data" / "meta" / "rosters.csv",
          newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        key = (r["series_id"], int(r["game_number"]))
        if r["participation_status"] == "active" and key in games:
            team_rows[(key, r["team_id"])].append(r)
for (key, team_id), rows in team_rows.items():
    if len(rows) != 5:  # same filter as data/build_data.py
        continue
    for r in rows:
        pc[(r["player_name"], r["character_name"])][0] += 1
        pc[(r["player_name"], r["character_name"])][1] += \
            1 if games[key] == team_id else 0
faker_viktor = [e for e in eng.players["Faker"]["pool"]
                if e["champion"] == "Viktor"][0]
check("Faker-Viktor pool matches raw rosters",
      [faker_viktor["games"], faker_viktor["wins"]]
      == pc[("Faker", "Viktor")])

# --- strength model ---------------------------------------------------
check("shrinkage pulls tiny samples to 0.5",
      shrunk_rate(3, 3, 100) < shrunk_rate(187, 350, 100))
check("Varus adc role rate uses role data",
      eng.role_rate("Varus", "adc") != eng.champ_rate("Varus"))
check("comfort delta positive for signature pick",
      eng.comfort_delta("Faker", "Viktor", 3) > 0)
check("comfort delta zero off-pool",
      eng.comfort_delta("Faker", "Varus", 3) == 0.0)
check("comfort worth more late (scarcity)",
      eng.comfort_delta("Faker", "Viktor", 5)
      > eng.comfort_delta("Faker", "Viktor", 1))

# --- role filtering -----------------------------------------------------
check("Varus eligible adc", eng.role_eligible("Zven", "Varus", "adc"))
check("Varus not eligible support for non-player",
      not eng.role_eligible("Vulcan", "Varus", "support"))
check("comfort override: played champion eligible",
      eng.role_eligible("Faker", "Galio", "mid"))

# --- reach probabilities --------------------------------------------------
def p_const(g, a, b):
    return 0.5

reach00 = eng.reach_probs(3, 0, 0, p_const)
check("reach game1 = 1", reach00[1] == 1.0)
check("reach game5 at 0-0 = 0.375 (fair coin)",
      abs(reach00[5] - 0.375) < 1e-9)
reach20 = eng.reach_probs(3, 2, 0, p_const)
check("reach game4 at 2-0 = 0.5", abs(reach20[4] - 0.5) < 1e-9)
check("reach falls when ahead", reach20[4] < reach00[4])

# --- opportunity cost (allocation DP) --------------------------------------
reach = eng.reach_probs(3, 0, 0, p_const)
loss_varus = eng.opportunity_cost("Zven", "Varus", "adc", 1, reach)
loss_weak = eng.opportunity_cost("Zven", "Draven", "adc", 1, reach)
check("future loss >= 0", loss_varus >= 0 and loss_weak >= 0)
check("signature pick costs more to spend early",
      loss_varus > loss_weak)
check("no future loss in final game",
      eng.opportunity_cost("Zven", "Varus", "adc", 5, reach) == 0.0)
reach_short = eng.reach_probs(3, 2, 0, p_const)
check("future loss shrinks when series likely short",
      eng.opportunity_cost("Zven", "Varus", "adc", 3, reach_short)
      <= eng.opportunity_cost("Zven", "Varus", "adc", 3, reach))

# --- draft simulation --------------------------------------------------------
ctx = {"our_team": "Cloud9 Kia", "opp_team": "T1",
       "side_for_game": lambda g: "blue" if g % 2 == 1 else "red"}
sim = eng.simulate_game(ctx, 1, frozenset(), 1.0, reach)
check("both teams field 5 picks",
      len(sim["our_picks"]) == 5 and len(sim["opp_picks"]) == 5)
check("both draft values sane (> 0.5)",
      sim["our_draft_value"] > 0.5 and sim["opp_draft_value"] > 0.5)
check("no pick overlap between teams",
      not (set(sim["our_picks"].values()) & set(sim["opp_picks"].values())))
check("bans never hit fearless pool",
      not (set(sim["our_bans"]) & set(sim["our_picks"].values())))
check("win prob in (0,1)", 0 < sim["win_prob"] < 1)

# --- sequence search -----------------------------------------------------------
plan = eng.plan_series("Cloud9 Kia", "T1", format_games=5)
check("optimal >= baseline (expectimax dominance)",
      plan["series_win_prob"] >= plan["baseline_series_win_prob"])
check("planning edge non-negative", plan["planning_edge"] >= 0)
all_picks = []
for g in plan["games"]:
    all_picks += list(g["our_picks"].values()) + list(g["opp_picks"].values())
check("Fearless invariant: no champion picked twice on modal path",
      len(all_picks) == len(set(all_picks)))
check("modal path ends at series decision",
      len(plan["games"]) >= 3)
plan2 = eng.plan_series("Cloud9 Kia", "T1", format_games=5)
check("deterministic output",
      plan["series_win_prob"] == plan2["series_win_prob"]
      and plan["games"][0]["our_picks"] == plan2["games"][0]["our_picks"])

used20 = ["Varus", "Vi", "Azir", "Renekton", "Rumble", "Pantheon",
          "Taliyah", "Yone", "Poppy", "Jayce", "Gwen", "Nautilus",
          "Alistar", "Ezreal", "Kalista", "Ambessa", "Xin Zhao",
          "Rakan", "Neeko", "Orianna"]
plan_mid = eng.plan_series("Cloud9 Kia", "T1", format_games=5,
                           score_us=1, score_opp=1, used_picks=used20,
                           our_side_next="red")
mid_picks = []
for g in plan_mid["games"]:
    mid_picks += list(g["our_picks"].values()) + list(g["opp_picks"].values())
check("mid-series: used picks never re-picked",
      not (set(mid_picks) & set(used20)))
check("mid-series advice respects used pool",
      all(c["champion"] not in used20
          for role in plan_mid["next_game_advice"]["picks"].values()
          for c in role["candidates"]))
check("opportunity curves present for comfort picks",
      len(plan_mid["next_game_advice"]["opportunity_curves"]) > 0)
check("collapse risk covers both rosters",
      len(plan_mid["collapse_risk"]) == 10)

plan_mid_reordered = eng.plan_series(
    "Cloud9 Kia", "T1", format_games=5, score_us=1, score_opp=1,
    used_picks=list(reversed(used20)), our_side_next="red")
check("used-pool order keeps series probability",
      plan_mid["series_win_prob"] == plan_mid_reordered["series_win_prob"])
check("used-pool order keeps game-1 picks",
      plan_mid["games"][0]["our_picks"]
      == plan_mid_reordered["games"][0]["our_picks"]
      and plan_mid["games"][0]["opp_picks"]
      == plan_mid_reordered["games"][0]["opp_picks"])

plan_bo5_decider = eng.plan_series(
    "Cloud9 Kia", "T1", format_games=5, score_us=2, score_opp=2)
check("bo5 decider plan has exactly 1 game",
      len(plan_bo5_decider["games"]) == 1)
check("bo5 decider probability equals game win probability",
      abs(plan_bo5_decider["series_win_prob"]
          - plan_bo5_decider["games"][0]["win_prob"]) <= 0.0001)
check("bo5 decider planning edge is zero",
      plan_bo5_decider["planning_edge"] == 0.0)

available12 = set(list(eng.champions)[:12])
used_except12 = [champ for champ in eng.champions
                 if champ not in available12]
plan_pool_exhausted = eng.plan_series(
    "Cloud9 Kia", "T1", format_games=5, score_us=2, score_opp=2,
    used_picks=used_except12)
pool_game = plan_pool_exhausted["games"][0]
our_pool_picks = list(pool_game["our_picks"].values())
opp_pool_picks = list(pool_game["opp_picks"].values())
check("pool exhaustion documents current underfilled draft (4, 0)",
      len(our_pool_picks) == 4 and len(set(our_pool_picks)) == 4
      and len(opp_pool_picks) == 0)
check("pool exhaustion: picks are unused and do not overlap",
      not (set(our_pool_picks) & set(used_except12))
      and not (set(opp_pool_picks) & set(used_except12))
      and not (set(our_pool_picks) & set(opp_pool_picks)))

plan_bo3_decider = eng.plan_series(
    "Cloud9 Kia", "T1", format_games=3, score_us=1, score_opp=1)
check("bo3 decider plan has exactly 1 game",
      len(plan_bo3_decider["games"]) == 1)

plan_red = eng.plan_series("Cloud9 Kia", "T1", format_games=5,
                           our_side_next="red")
check("fresh bo5 sides alternate red-blue-red",
      [g["side"] for g in plan_red["games"][:3]]
      == ["red", "blue", "red"])

plan_bo3 = eng.plan_series("Cloud9 Kia", "T1", format_games=3)
check("bo3 plan has at most 3 games", len(plan_bo3["games"]) <= 3)

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILURES: {FAILURES}")
    sys.exit(1)
print("ALL TESTS PASS")
