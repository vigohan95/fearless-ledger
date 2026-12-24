#!/usr/bin/env python3
"""Build Fearless Ledger aggregates from GRID meta tables.

Inputs (local only, never redistributed):
  ~/workspace/cloud9-jetbrains/data/meta/{games,rosters,players}.csv
  ~/workspace/cloud9-jetbrains/sample-aggregate.json
  ~/workspace/proactivity/cloud9-probe/grid/out/fearless_depth.json

Output: data/aggregates.json — aggregate statistics only:
  - champions with inferred role distribution
  - players with role + comfort pools (games/wins per champion)
  - teams with derived starting rosters (most-played player per role)
  - empirical comfort-decay and ban-economy curves
  - series-length empirical distribution
  - validation metrics for the role inference

Role inference: GRID meta tables carry no role column. Roles are inferred
by constrained assignment — in every game each team's five players occupy
five distinct roles. We alternate (a) assigning roles to each team-game's
five (player, champion) pairs to maximize champion-role + player-role
affinity under the distinctness constraint, and (b) re-estimating
affinities from assignments. A small seed set of near-unambiguous
champions per role anchors the label permutation. Validation metrics
(player role purity, champion modal-role share) are emitted so the
inference quality is auditable, and the model doc states the method.

Run: nice -n 15 python3 data/build_data.py
"""
from __future__ import annotations

import csv
import itertools
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
META = ROOT.parent / "data" / "meta"
SAMPLE_AGG = ROOT.parent / "sample-aggregate.json"
DEPTH = (
    ROOT.parent.parent / "proactivity" / "cloud9-probe" / "grid" / "out"
    / "fearless_depth.json"
)
OUT = ROOT / "data" / "aggregates.json"

ROLES = ["top", "jungle", "mid", "adc", "support"]

# Seed anchors: champions whose professional role is effectively
# unambiguous in the 2025-2026 meta. Used only to fix the label
# permutation; affinities are then learned from data.
ANCHORS = {
    "top": ["Aatrox", "Renekton", "K'Sante", "Rumble", "Gnar", "Jax",
            "Camille", "Gwen", "Sion", "Ornn"],
    "jungle": ["Vi", "Sejuani", "Xin Zhao", "Jarvan IV", "Wukong",
               "Skarner", "Nocturne", "Lee Sin", "Nidalee", "Trundle"],
    "mid": ["Azir", "Ahri", "Orianna", "Taliyah", "Corki", "Ryze",
            "Viktor", "Syndra", "Akali", "Sylas"],
    "adc": ["Varus", "Ezreal", "Ashe", "Kai'Sa", "Jinx", "Caitlyn",
            "Xayah", "Sivir", "Lucian", "Kalista"],
    "support": ["Nautilus", "Alistar", "Rakan", "Rell", "Leona",
                "Braum", "Bard", "Karma", "Lulu", "Renata Glasc"],
}


def load_games():
    """Valid finished games: {(series_id, game_number): {winner, teams}}."""
    games = {}
    with open(META / "games.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["title"] != "lol":
                continue
            if r["finished"] != "True" or r["session_valid"] != "True":
                continue
            games[(r["series_id"], int(r["game_number"]))] = {
                "winner_team_id": r["winner_team_id"],
                "team1_id": r["team1_id"], "team1_name": r["team1_name"],
                "team1_side": r["team1_side"],
                "team2_id": r["team2_id"], "team2_name": r["team2_name"],
                "team2_side": r["team2_side"],
            }
    return games


def load_team_games(games):
    """[(game_key, team_id, side, [(player, champion), ...]), ...]"""
    per = defaultdict(list)
    with open(META / "rosters.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["participation_status"] != "active":
                continue
            key = (r["series_id"], int(r["game_number"]))
            if key not in games:
                continue
            per[(key, r["team_id"])].append(r)
    team_games = []
    skipped = 0
    for (key, team_id), rows in per.items():
        if len(rows) != 5:
            skipped += 1
            continue
        g = games[key]
        side = g["team1_side"] if team_id == g["team1_id"] else g["team2_side"]
        team_games.append({
            "key": key, "team_id": team_id, "side": side,
            "won": g["winner_team_id"] == team_id,
            "pairs": [(r["player_name"], r["character_name"]) for r in rows],
        })
    return team_games, skipped


def infer_roles(team_games, rounds=10, use_player_affinity=True):
    champ_aff = defaultdict(lambda: {r: 1.0 for r in ROLES})
    for role, names in ANCHORS.items():
        for n in names:
            champ_aff[n] = {r: (40.0 if r == role else 0.2) for r in ROLES}
    player_aff = defaultdict(lambda: {r: 1.0 for r in ROLES})
    perms = list(itertools.permutations(ROLES))

    assignments = []
    for _ in range(rounds):
        assignments = []
        champ_counts = defaultdict(Counter)
        player_counts = defaultdict(Counter)
        for tg in team_games:
            pairs = tg["pairs"]
            best, best_score = None, -1e18
            for perm in perms:
                s = 0.0
                for (player, champ), role in zip(pairs, perm):
                    s += math.log(champ_aff[champ][role] + 0.05)
                    if use_player_affinity:
                        s += math.log(player_aff[player][role] + 0.05)
                if s > best_score:
                    best, best_score = perm, s
            assignments.append(best)
            for (player, champ), role in zip(pairs, best):
                champ_counts[champ][role] += 1
                player_counts[player][role] += 1
        for champ, counts in champ_counts.items():
            champ_aff[champ] = {r: counts.get(r, 0) + 0.3 for r in ROLES}
        for player, counts in player_counts.items():
            player_aff[player] = {r: counts.get(r, 0) + 0.3 for r in ROLES}
    return assignments


def main():
    games = load_games()
    team_games, skipped = load_team_games(games)
    assignments = infer_roles(team_games)

    # Per (player, champion) and per (champion, role) tallies.
    pc = defaultdict(lambda: {"games": 0, "wins": 0})
    player_role_games = defaultdict(Counter)
    champ_role_games = defaultdict(Counter)
    champ_role_wins = defaultdict(Counter)
    player_teams = defaultdict(Counter)
    team_role_player_games = defaultdict(Counter)  # (team, role) -> player
    for tg, roles in zip(team_games, assignments):
        for (player, champ), role in zip(tg["pairs"], roles):
            pc[(player, champ)]["games"] += 1
            pc[(player, champ)]["wins"] += 1 if tg["won"] else 0
            player_role_games[player][role] += 1
            champ_role_games[champ][role] += 1
            champ_role_wins[champ][role] += 1 if tg["won"] else 0
            player_teams[player][tg["team_id"]] += 1
            team_role_player_games[(tg["team_id"], role)][player] += 1

    # Validation: player role purity (share of games in modal role).
    purities, weighted_num, weighted_den = [], 0, 0
    for player, counts in player_role_games.items():
        total = sum(counts.values())
        if total >= 5:
            purities.append(max(counts.values()) / total)
        weighted_num += max(counts.values())
        weighted_den += total
    purities.sort()
    median_purity = purities[len(purities) // 2] if purities else 0.0

    # Non-circular validation: assign roles using champion affinity only
    # (player affinity disabled), then measure how consistently each
    # player lands in one role. High purity here cannot be an artifact
    # of the player-affinity term.
    champ_only = infer_roles(team_games, use_player_affinity=False)
    co_player_roles = defaultdict(Counter)
    for tg, roles in zip(team_games, champ_only):
        for (player, _champ), role in zip(tg["pairs"], roles):
            co_player_roles[player][role] += 1
    co_num = sum(max(c.values()) for c in co_player_roles.values())
    co_den = sum(sum(c.values()) for c in co_player_roles.values())
    champ_only_purity = co_num / co_den if co_den else None

    sample = json.loads(SAMPLE_AGG.read_text())
    depth = json.loads(DEPTH.read_text())
    team_names = {t["id"]: t["name"] for t in sample["teams"]}
    team_by_id = {t["id"]: t for t in sample["teams"]}

    champions = []
    for c in sample["champions"]:
        role_counts = champ_role_games.get(c["name"], Counter())
        total_role_games = sum(role_counts.values())
        roles = {}
        for role in ROLES:
            n = role_counts.get(role, 0)
            if n >= 3 and total_role_games and n / total_role_games >= 0.12:
                roles[role] = {
                    "games": n,
                    "share": round(n / total_role_games, 3),
                    "wins": champ_role_wins[c["name"]][role],
                }
        primary = max(role_counts, key=role_counts.get) if role_counts else None
        champions.append({
            "name": c["name"], "picks": c["picks"], "bans": c["bans"],
            "pick_wins": c["pick_wins"],
            "blue_picks": c["blue_picks"], "red_picks": c["red_picks"],
            "primary_role": primary, "roles": roles,
            "role_counts": {r: role_counts.get(r, 0) for r in ROLES},
            "role_games_total": total_role_games,
        })

    players = []
    for player, counts in sorted(player_role_games.items()):
        total = sum(counts.values())
        if total < 3:
            continue
        modal_role, modal_n = counts.most_common(1)[0]
        purity = modal_n / total
        pool = [
            {"champion": champ, "games": v["games"], "wins": v["wins"]}
            for (p, champ), v in pc.items() if p == player
        ]
        pool.sort(key=lambda x: (-x["games"], -x["wins"], x["champion"]))
        team_id = player_teams[player].most_common(1)[0][0]
        players.append({
            "name": player, "team_id": team_id,
            "team": team_names.get(team_id, team_id),
            "role": modal_role, "role_purity": round(purity, 3),
            "games": total, "pool": pool,
        })

    teams = []
    for t in sample["teams"]:
        roster = {}
        for role in ROLES:
            counts = team_role_player_games.get((t["id"], role), Counter())
            if counts:
                name, n = counts.most_common(1)[0]
                roster[role] = {"player": name, "games": n}
        teams.append({
            "id": t["id"], "name": t["name"],
            "games_played": t["games_played"], "games_won": t["games_won"],
            "blue_games": t["blue_games"], "blue_wins": t["blue_wins"],
            "red_games": t["red_games"], "red_wins": t["red_wins"],
            "roster": roster,
        })

    # Empirical series length by format (games per valid series).
    series_games = Counter()
    for (sid, _gn) in games:
        series_games[sid] += 1
    length_counts = Counter(series_games.values())

    out = {
        "meta": {
            "source": "GRID LoL official starter dataset (aggregates only)",
            "games_used": len(games),
            "team_games_used": len(team_games),
            "team_games_skipped_not_5_players": skipped,
            "champions": len(champions),
            "players": len(players),
            "teams": len(teams),
            "role_inference": {
                "method": "constrained assignment (5 distinct roles per "
                          "team-game), seed anchors fix label permutation",
                "player_role_purity_median_ge5_games": round(median_purity, 3),
                "player_role_purity_weighted": round(
                    weighted_num / weighted_den, 3) if weighted_den else None,
                "player_role_purity_champion_only_assignment": round(
                    champ_only_purity, 3) if champ_only_purity else None,
                "players_ge5_games": len(purities),
            },
            "blue_win_rate": sample["summary"]["side"]["blue"]["win_rate"],
            "fearless_check": sample["summary"]["fearless_check"],
        },
        "comfort_decay_by_game_number":
            depth["comfort_decay_by_game_number"],
        "ban_economy_by_game_number": depth["ban_economy_by_game_number"],
        "series_length_counts": {str(k): v for k, v in
                                 sorted(length_counts.items())},
        "champions": champions,
        "players": players,
        "teams": teams,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(f"wrote {OUT} ({OUT.stat().st_size/1024:.0f} KB)")
    print(json.dumps(out["meta"], indent=1))


if __name__ == "__main__":
    main()
