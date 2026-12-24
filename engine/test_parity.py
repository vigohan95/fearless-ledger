#!/usr/bin/env python3
"""Python <-> JS engine parity test.

Runs fixed scenarios through engine.py and engine.js (Node) and compares
series probabilities (tolerance 0.002), per-game lambdas, picks, and bans.
Run: nice -n 15 python3 engine/test_parity.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine import Engine

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

SCENARIOS = [
    {"our_team": "Cloud9 Kia", "opp_team": "T1", "format_games": 5,
     "score_us": 0, "score_opp": 0, "used_picks": [],
     "our_side_next": "blue"},
    {"our_team": "Cloud9 Kia", "opp_team": "T1", "format_games": 5,
     "score_us": 1, "score_opp": 1,
     "used_picks": ["Varus", "Vi", "Azir", "Renekton", "Rumble",
                    "Pantheon", "Taliyah", "Yone", "Poppy", "Jayce",
                    "Gwen", "Nautilus", "Alistar", "Ezreal", "Kalista",
                    "Ambessa", "Xin Zhao", "Rakan", "Neeko", "Orianna"],
     "our_side_next": "red"},
    {"our_team": "Gen.G Esports", "opp_team": "Hanwha Life Esports",
     "format_games": 3, "score_us": 1, "score_opp": 0,
     "used_picks": ["Rumble", "Vi", "Azir", "Varus", "Alistar",
                    "Ezreal", "Renekton", "Sejuani", "Corki", "Nautilus"],
     "our_side_next": "blue"},
]

NODE_RUNNER = """
const fs = require("fs");
const { Engine } = require(process.argv[2]);
const data = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const scenarios = JSON.parse(fs.readFileSync(process.argv[4], "utf8"));
const eng = new Engine(data);
const out = scenarios.map((s) => eng.planSeries(
  s.our_team, s.opp_team, s.format_games, s.score_us, s.score_opp,
  s.used_picks, s.our_side_next));
fs.writeFileSync(process.argv[5], JSON.stringify(out));
"""


def main():
    eng = Engine.from_file()
    py_results = []
    for s in SCENARIOS:
        py_results.append(eng.plan_series(
            s["our_team"], s["opp_team"], format_games=s["format_games"],
            score_us=s["score_us"], score_opp=s["score_opp"],
            used_picks=s["used_picks"], our_side_next=s["our_side_next"]))

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "runner.js").write_text(NODE_RUNNER)
        (td / "scenarios.json").write_text(json.dumps(SCENARIOS))
        subprocess.run(
            ["node", str(td / "runner.js"), str(HERE / "engine.js"),
             str(ROOT / "data" / "aggregates.json"),
             str(td / "scenarios.json"), str(td / "out.json")],
            check=True, timeout=600)
        js_results = json.loads((td / "out.json").read_text())

    failures = []
    for i, (py, js) in enumerate(zip(py_results, js_results)):
        tag = f"scenario {i + 1}"
        for field in ("series_win_prob", "baseline_series_win_prob",
                      "planning_edge"):
            if abs(py[field] - js[field]) > 0.002:
                failures.append(
                    f"{tag} {field}: py={py[field]} js={js[field]}")
        if len(py["games"]) != len(js["games"]):
            failures.append(f"{tag} game count differs")
            continue
        for gp, gj in zip(py["games"], js["games"]):
            if gp["lambda"] != gj["lambda"]:
                failures.append(
                    f"{tag} G{gp['game']} lambda py={gp['lambda']} "
                    f"js={gj['lambda']}")
            if gp["our_picks"] != gj["our_picks"]:
                failures.append(
                    f"{tag} G{gp['game']} our_picks differ: "
                    f"py={gp['our_picks']} js={gj['our_picks']}")
            if gp["opp_picks"] != gj["opp_picks"]:
                failures.append(
                    f"{tag} G{gp['game']} opp_picks differ")
            if gp["our_bans"] != gj["our_bans"]:
                failures.append(f"{tag} G{gp['game']} our_bans differ")
            if abs(gp["win_prob"] - gj["win_prob"]) > 0.002:
                failures.append(
                    f"{tag} G{gp['game']} win_prob py={gp['win_prob']} "
                    f"js={gj['win_prob']}")
        print(f"{tag}: py series={py['series_win_prob']} "
              f"js series={js['series_win_prob']} "
              f"edge py={py['planning_edge']} js={js['planning_edge']}")

    if failures:
        print("\nPARITY FAILURES:")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    print("\nPARITY OK")


if __name__ == "__main__":
    main()
