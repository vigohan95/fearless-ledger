#!/usr/bin/env python3
"""Fearless Ledger engine v2 (Python reference implementation).

Implements docs/MODEL.md: role-filtered candidates, data-derived
comfort pools, score-aware series-reach probabilities, per-game draft
simulation, and two-team expectimax sequence search over the remaining
games of a Fearless series. The JS port in engine.js mirrors this file
and is parity-tested against it.

Run the demo:  nice -n 15 python3 engine/engine.py
Run tests:     nice -n 15 python3 engine/test_engine.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_PATH = HERE.parent / "data" / "aggregates.json"

ROLES = ["top", "jungle", "mid", "adc", "support"]
PRIOR_CHAMP = 100.0
PRIOR_ROLE = 40.0
PRIOR_PLAYER_CHAMP = 6.0
PRIOR_TEAM = 60.0
TEAM_DAMPEN = 0.5
DRAFT_K = 1.0
SIDE_LOGIT = 0.107  # empirical blue edge: logit(0.5268)
LAMBDAS = [0.0, 0.5, 1.0, 1.5]
OPP_LAMBDA = 1.0


def shrunk_rate(wins, games, prior_w, prior_rate=0.5):
    if games <= 0:
        return prior_rate
    return (wins + prior_rate * prior_w) / (games + prior_w)


def logit(p):
    p = min(max(p, 1e-6), 1 - 1e-6)
    return math.log(p / (1 - p))


def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-x))


class Engine:
    def __init__(self, data):
        self.data = data
        self.champions = {c["name"]: c for c in data["champions"]}
        self.players = {p["name"]: p for p in data["players"]}
        self.teams = {t["name"]: t for t in data["teams"]}
        self.top3_share = {
            int(g): v["top3_share"]
            for g, v in data["comfort_decay_by_game_number"].items()
        }
        self._pool_cache = {}
        self._value_cache = {}
        self._table_cache = {}
        self._loss_cache = {}

    @classmethod
    def from_file(cls, path=DATA_PATH):
        return cls(json.loads(Path(path).read_text()))

    # --- strength ---------------------------------------------------
    def champ_rate(self, name):
        c = self.champions.get(name)
        if not c:
            return 0.5
        return shrunk_rate(c["pick_wins"], c["picks"], PRIOR_CHAMP)

    def role_rate(self, name, role):
        c = self.champions.get(name)
        if not c:
            return 0.5
        base = self.champ_rate(name)
        r = c["roles"].get(role)
        if not r or r["games"] < 10:
            return base
        return shrunk_rate(r["wins"], r["games"], PRIOR_ROLE, base)

    def player_pool(self, player):
        if player not in self._pool_cache:
            p = self.players.get(player)
            self._pool_cache[player] = (
                {e["champion"]: e for e in p["pool"]} if p else {}
            )
        return self._pool_cache[player]

    def comfort_delta(self, player, champ, game):
        pool = self.player_pool(player)
        entry = pool.get(champ)
        if not entry:
            return 0.0
        base = self.champ_rate(champ)
        pc_rate = shrunk_rate(
            entry["wins"], entry["games"], PRIOR_PLAYER_CHAMP, base)
        scarcity = 1.0 + (1.0 - self.top3_share.get(game, 0.3))
        return (pc_rate - base) * scarcity

    def pick_value_now(self, player, champ, role, game):
        key = (player, champ, role, game)
        if key not in self._value_cache:
            self._value_cache[key] = (
                self.role_rate(champ, role) - 0.5) + self.comfort_delta(
                    player, champ, game)
        return self._value_cache[key]

    def _value_table(self, player, role, game):
        """Role-eligible champions sorted by value now, descending."""
        key = (player, role, game)
        if key not in self._table_cache:
            rows = [
                (self.pick_value_now(player, name, role, game), name)
                for name in self.champions
                if self.role_eligible(player, name, role)
            ]
            rows.sort(key=lambda x: (-x[0], x[1]))
            self._table_cache[key] = rows
        return self._table_cache[key]

    def role_eligible(self, player, champ, role):
        c = self.champions.get(champ)
        if not c or c["picks"] <= 0:
            return False
        if champ in self.player_pool(player):
            return True  # comfort evidence overrides thin global data
        r = c["roles"].get(role)
        return bool(r and r["games"] >= 3 and r["share"] >= 0.12)

    def candidates(self, player, role, used, banned=frozenset()):
        out = []
        for name in self.champions:
            if name in used or name in banned:
                continue
            if self.role_eligible(player, name, role):
                out.append(name)
        return out

    # --- series probabilities ----------------------------------------
    def team_rate(self, team_name):
        t = self.teams[team_name]
        return shrunk_rate(t["games_won"], t["games_played"], PRIOR_TEAM)

    def base_game_prob(self, our_team, opp_team, our_side):
        diff = logit(self.team_rate(our_team)) - logit(
            self.team_rate(opp_team))
        side = SIDE_LOGIT if our_side == "blue" else -SIDE_LOGIT
        return sigmoid(TEAM_DAMPEN * diff + side)

    def reach_probs(self, wins_needed, score_us, score_opp, p_game):
        """P(series reaches game k) for k > current game, via score DP.

        p_game(game_number, wins_us, wins_opp) -> P(we win that game).
        """
        # dist over (wins_us, wins_opp) after each game
        dist = {(score_us, score_opp): 1.0}
        reach = {}
        game = score_us + score_opp + 1
        max_game = 2 * wins_needed - 1
        while game <= max_game:
            reach[game] = sum(dist.values())
            nxt = {}
            for (wu, wo), prob in dist.items():
                p = p_game(game, wu, wo)
                for state, pp in (((wu + 1, wo), p), ((wu, wo + 1), 1 - p)):
                    if state[0] >= wins_needed or state[1] >= wins_needed:
                        continue
                    nxt[state] = nxt.get(state, 0.0) + prob * pp
            dist = nxt
            game += 1
        return reach

    # --- pool allocation DP -------------------------------------------
    def _pool_set(self, player, role, game, used, max_games):
        cands = [
            name for name in self.champions
            if name not in used and self.role_eligible(player, name, role)
        ]
        cands.sort(key=lambda c: (
            -max(self.pick_value_now(player, c, role, g)
                 for g in range(game, max_games + 1)), c))
        return frozenset(cands[:12])

    def _pool_value(self, player, role, game, pool, reach, max_games,
                    cache):
        """G_game(pool): max reach-weighted future draft value."""
        if game > max_games or not pool:
            return 0.0
        key = (player, role, game, pool)
        if key in cache:
            return cache[key]
        w = reach.get(game, 0.0)
        best = 0.0
        for champ in pool:
            v = w * self.pick_value_now(player, champ, role, game) + \
                self._pool_value(player, role, game + 1,
                                 pool - {champ}, reach, max_games, cache)
            if v > best:
                best = v
        cache[key] = best
        return best

    def _future_losses(self, player, role, game, reach, used, max_games):
        """{champion: L} for the player's pool at `game`, cached."""
        reach_key = tuple(round(reach.get(g, 0.0), 4)
                            for g in range(game, max_games + 1))
        key = (player, role, game, used, reach_key)
        if key in self._loss_cache:
            return self._loss_cache[key]
        losses = {}
        if game < max_games:
            pool = self._pool_set(player, role, game, used, max_games)
            cache = {}
            with_all = self._pool_value(
                player, role, game + 1, pool, reach, max_games, cache)
            for champ in pool:
                without = self._pool_value(
                    player, role, game + 1, pool - {champ}, reach,
                    max_games, cache)
                losses[champ] = max(0.0, with_all - without)
        self._loss_cache[key] = losses
        return losses

    def future_loss(self, player, champ, role, game, reach, used,
                    max_games):
        """L(champ): reach-weighted future value destroyed by spending
        champ at `game` (allocation loss from the pool DP)."""
        return self._future_losses(
            player, role, game, reach, used, max_games).get(champ, 0.0)

    def opportunity_cost(self, player, champ, role, game, reach,
                         used=frozenset()):
        max_games = max(reach) if reach else game
        return self.future_loss(
            player, champ, role, game, reach, used, max_games)

    # --- draft simulation ---------------------------------------------
    def _roster(self, team_name):
        t = self.teams[team_name]
        return {role: t["roster"][role]["player"]
                for role in ROLES if role in t["roster"]}

    def _ban_targets(self, opp_roster, game, reach, used, n=5):
        scored = []
        for role, player in opp_roster.items():
            for champ in self.player_pool(player):
                if champ in used:
                    continue
                if not self.role_eligible(player, champ, role):
                    continue
                total = self.pick_value_now(player, champ, role, game) + \
                    self.opportunity_cost(player, champ, role, game, reach, used)
                scored.append((total, champ))
        scored.sort(key=lambda x: (-x[0], x[1]))
        seen, out = set(), []
        for _total, champ in scored:
            if champ not in seen:
                seen.add(champ)
                out.append(champ)
            if len(out) >= n:
                break
        return out

    def _draft_team(self, roster, game, reach, used, banned, lam):
        # Role order: fewest viable candidates first (scarcity order).
        cand = {role: self.candidates(player, role, used, banned)
                for role, player in roster.items()}
        order = sorted(roster, key=lambda r: (len(cand[r]), r))
        picks, value = {}, 0.0
        taken = set(used) | set(banned)
        for role in order:
            player = roster[role]
            best, best_key = None, None
            for champ in cand[role]:
                if champ in taken:
                    continue
                net = self.pick_value_now(player, champ, role, game) - \
                    lam * self.opportunity_cost(
                        player, champ, role, game, reach, used)
                key = (net, self.champions[champ]["picks"] +
                       self.champions[champ]["bans"])
                if best_key is None or key > best_key or (
                        key == best_key and champ < best):
                    best, best_key = champ, key
            if best is None:  # pool exhausted: fall back to any champion
                rest = [c for c in self.champions
                        if c not in taken and self.champions[c]["picks"] > 0]
                best = max(rest, key=lambda c: self.pick_value_now(
                    player, c, role, game)) if rest else None
            if best is not None:
                picks[role] = best
                taken.add(best)
                value += self.pick_value_now(player, best, role, game)
        return picks, value

    def simulate_game(self, ctx, game, used, lam, reach):
        our_roster = self._roster(ctx["our_team"])
        opp_roster = self._roster(ctx["opp_team"])
        our_bans = self._ban_targets(opp_roster, game, reach, used)
        opp_bans = self._ban_targets(our_roster, game, reach, used)
        banned = set(our_bans) | set(opp_bans)
        our_picks, our_value = self._draft_team(
            our_roster, game, reach, used, banned, lam)
        opp_picks, opp_value = self._draft_team(
            opp_roster, game, reach, used | set(our_picks.values()),
            banned, OPP_LAMBDA)
        side = ctx["side_for_game"](game)
        diff = logit(self.team_rate(ctx["our_team"])) - logit(
            self.team_rate(ctx["opp_team"]))
        side_logit = SIDE_LOGIT if side == "blue" else -SIDE_LOGIT
        p = sigmoid(TEAM_DAMPEN * diff + DRAFT_K * (our_value - opp_value)
                    + side_logit)
        new_used = used | set(our_picks.values()) | set(opp_picks.values())
        return {
            "game": game, "side": side, "lambda": lam,
            "our_bans": our_bans, "opp_bans": opp_bans,
            "our_picks": our_picks, "opp_picks": opp_picks,
            "our_draft_value": round(our_value, 4),
            "opp_draft_value": round(opp_value, 4),
            "win_prob": p, "used_after": new_used,
        }

    # --- sequence search ------------------------------------------------
    def plan_series(self, our_team, opp_team, format_games=5,
                    score_us=0, score_opp=0, used_picks=(),
                    our_side_next="blue"):
        wins_needed = format_games // 2 + 1
        start_game = score_us + score_opp + 1

        def side_for_game(game):
            # Sides alternate; our_side_next applies to start_game.
            if (game - start_game) % 2 == 0:
                return our_side_next
            return "red" if our_side_next == "blue" else "blue"

        ctx = {"our_team": our_team, "opp_team": opp_team,
               "side_for_game": side_for_game}

        def reach_for(game, wu, wo):
            def p_game(g, a, b):
                return self.base_game_prob(
                    our_team, opp_team, side_for_game(g))
            return self.reach_probs(wins_needed, wu, wo, p_game)

        memo = {}
        nodes = [0]

        def value(game, wu, wo, used):
            if wu >= wins_needed:
                return 1.0
            if wo >= wins_needed:
                return 0.0
            key = (game, wu, wo, used)
            if key in memo:
                return memo[key]
            nodes[0] += 1
            reach = reach_for(game, wu, wo)
            best = -1.0
            for lam in LAMBDAS:
                sim = self.simulate_game(ctx, game, used, lam, reach)
                v = sim["win_prob"] * value(
                    game + 1, wu + 1, wo, sim["used_after"]) + \
                    (1 - sim["win_prob"]) * value(
                        game + 1, wu, wo + 1, sim["used_after"])
                best = max(best, v)
            memo[key] = best
            return best

        def fixed_policy_value(lam_fixed):
            memo2 = {}

            def v2(game, wu, wo, used):
                if wu >= wins_needed:
                    return 1.0
                if wo >= wins_needed:
                    return 0.0
                key = (game, wu, wo, used)
                if key in memo2:
                    return memo2[key]
                reach = reach_for(game, wu, wo)
                sim = self.simulate_game(ctx, game, used, lam_fixed, reach)
                v = sim["win_prob"] * v2(
                    game + 1, wu + 1, wo, sim["used_after"]) + \
                    (1 - sim["win_prob"]) * v2(
                        game + 1, wu, wo + 1, sim["used_after"])
                memo2[key] = v
                return v

            return v2(start_game, score_us, score_opp, frozenset(used_picks))

        used0 = frozenset(used_picks)
        optimal = value(start_game, score_us, score_opp, used0)
        baseline = fixed_policy_value(0.0)

        # Modal path: follow optimal lambda and the likelier outcome.
        games, wu, wo, used = [], score_us, score_opp, used0
        game = start_game
        while wu < wins_needed and wo < wins_needed:
            reach = reach_for(game, wu, wo)
            best_lam, best_v, best_sim = None, -1.0, None
            for lam in LAMBDAS:
                sim = self.simulate_game(ctx, game, used, lam, reach)
                v = sim["win_prob"] * value(
                    game + 1, wu + 1, wo, sim["used_after"]) + \
                    (1 - sim["win_prob"]) * value(
                        game + 1, wu, wo + 1, sim["used_after"])
                if v > best_v:
                    best_lam, best_v, best_sim = lam, v, sim
            sim = dict(best_sim)
            sim["win_prob"] = round(sim["win_prob"], 4)
            sim["series_win_prob_from_here"] = round(best_v, 4)
            sim.pop("used_after")
            games.append(sim)
            if best_sim["win_prob"] >= 0.5:
                wu += 1
            else:
                wo += 1
            used = best_sim["used_after"]
            game += 1

        return {
            "our_team": our_team, "opp_team": opp_team,
            "format": format_games,
            "score": [score_us, score_opp],
            "series_win_prob": round(optimal, 4),
            "baseline_series_win_prob": round(baseline, 4),
            "planning_edge": round(optimal - baseline, 4),
            "search_nodes": nodes[0],
            "games": games,
            "next_game_advice": self._next_game_advice(
                ctx, start_game, score_us, score_opp, used0, wins_needed),
            "collapse_risk": self._collapse_risk(
                ctx, start_game, score_us, score_opp, used0, wins_needed),
        }

    def _next_game_advice(self, ctx, game, wu, wo, used, wins_needed):
        def p_game(g, a, b):
            return self.base_game_prob(
                ctx["our_team"], ctx["opp_team"], ctx["side_for_game"](g))
        reach = self.reach_probs(wins_needed, wu, wo, p_game)
        roster = self._roster(ctx["our_team"])
        opp_roster = self._roster(ctx["opp_team"])
        picks = {}
        curves = {}
        for role, player in roster.items():
            rows = []
            for champ in self.candidates(player, role, used):
                v_now = self.pick_value_now(player, champ, role, game)
                oc = self.opportunity_cost(player, champ, role, game, reach, used)
                rows.append({
                    "champion": champ,
                    "value_now": round(v_now, 4),
                    "opportunity_cost": round(oc, 4),
                    "net": round(v_now - oc, 4),
                    "in_comfort_pool": champ in self.player_pool(player),
                    "advice": "spend_now" if v_now - oc >= 0 else "hold",
                })
            rows.sort(key=lambda r: (-r["net"], -r["value_now"],
                                     r["champion"]))
            top = rows[:5]
            shown = {r["champion"] for r in top}
            top += [r for r in rows if r["in_comfort_pool"]
                    and r["champion"] not in shown][:4]
            picks[role] = {"player": player, "candidates": top}
            for r in top:
                if r["in_comfort_pool"]:
                    curves[r["champion"]] = [
                        {"game": g,
                         "net_if_spent": round(
                             self.pick_value_now(
                                 player, r["champion"], role, g)
                             - self.opportunity_cost(
                                 player, r["champion"], role, g, reach, used), 4)}
                        for g in sorted(reach) if g >= game
                    ]
        bans = []
        for role, player in opp_roster.items():
            for champ in self.player_pool(player):
                if champ in used or not self.role_eligible(
                        player, champ, role):
                    continue
                total = self.pick_value_now(player, champ, role, game) + \
                    self.opportunity_cost(player, champ, role, game, reach, used)
                bans.append({"champion": champ, "threatens": player,
                             "role": role,
                             "series_value": round(total, 4)})
        bans.sort(key=lambda b: (-b["series_value"], b["champion"]))
        return {"game": game, "picks": picks, "bans": bans[:5],
                "opportunity_curves": curves}

    def _allocation_path(self, player, role, game, used, reach,
                         max_games):
        """DP-optimal pick per remaining game for one player."""
        pool = self._pool_set(player, role, game, used, max_games)
        cache = {}
        path = {}
        g = game
        while g <= max_games and pool:
            w = reach.get(g, 0.0)
            best, best_v = None, -1e18
            for champ in pool:
                v = w * self.pick_value_now(player, champ, role, g) + \
                    self._pool_value(player, role, g + 1, pool - {champ},
                                     reach, max_games, cache)
                if v > best_v or (v == best_v and champ < best):
                    best, best_v = champ, v
            path[g] = best
            pool = pool - {best}
            g += 1
        return path

    def _collapse_risk(self, ctx, game, wu, wo, used, wins_needed):
        def p_game(g, a, b):
            return self.base_game_prob(
                ctx["our_team"], ctx["opp_team"], ctx["side_for_game"](g))
        reach = self.reach_probs(wins_needed, wu, wo, p_game)
        max_games = max(reach) if reach else game
        expected_need = sum(reach.values())
        out = []
        for side, team in (("us", ctx["our_team"]),
                           ("opp", ctx["opp_team"])):
            for role, player in self._roster(team).items():
                pool = self.player_pool(player)
                comfort = {c for c, e in pool.items()
                           if e["games"] >= 2 and c not in used}
                path = self._allocation_path(
                    player, role, game, used, reach, max_games)
                off_pool_game = None
                for g in sorted(path):
                    if self.comfort_delta(player, path[g], g) <= 0:
                        off_pool_game = g
                        break
                at_risk = len(comfort) < expected_need or (
                    off_pool_game is not None
                    and reach.get(off_pool_game, 0.0) >= 0.25)
                out.append({
                    "side": side, "player": player, "role": role,
                    "comfort_left": len(comfort),
                    "expected_games_needed": round(expected_need, 2),
                    "off_pool_game": off_pool_game,
                    "at_risk": at_risk,
                })
        return out


def demo():
    eng = Engine.from_file()
    plan = eng.plan_series("Cloud9 Kia", "T1", format_games=5)
    print(json.dumps(plan, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    demo()
