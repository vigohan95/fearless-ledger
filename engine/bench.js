// Bench: full Bo5 plan timing for the parity scenarios.
const fs = require("fs");
const path = require("path");
const data = JSON.parse(fs.readFileSync(
  path.join(__dirname, "..", "data", "aggregates.json"), "utf8"));
const {Engine} = require("./engine.js");
const eng = new Engine(data);

function bench(label, fn) {
  const t0 = process.hrtime.bigint();
  const r = fn();
  const ms = Number(process.hrtime.bigint() - t0) / 1e6;
  console.log(`${label}: ${ms.toFixed(1)} ms  series=${r.series_win_prob} ` +
    `edge=${r.planning_edge} nodes=${r.search_nodes}`);
  return ms;
}

bench("C9 vs T1 Bo5", () =>
  eng.planSeries("Cloud9 Kia", "T1", 5, 0, 0, [], "blue"));
bench("C9 vs T1 Bo5 (warm)", () =>
  eng.planSeries("Cloud9 Kia", "T1", 5, 0, 0, [], "blue"));
bench("Gen.G vs Hanwha Bo3", () =>
  eng.planSeries("Gen.G Esports", "Hanwha Life Esports", 3, 0, 0, [],
    "blue"));
