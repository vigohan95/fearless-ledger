// DOM-stub smoke test: loads aggregates + engine + app, runs plan(),
// asserts the headline, trajectory, game cards, advice, curve and risk
// sections all render. Run: node web/smoke_test.js
"use strict";
const fs = require("fs");
const path = require("path");
const ROOT = path.join(__dirname, "..");

class El {
  constructor() {
    this.innerHTML = "";
    this.textContent = "";
    this.value = "";
    this.disabled = false;
    this.dataset = {};
    this.attributes = {};
    this._listeners = {};
    this.classList = {
      toggle() {
      }, add() {
      }, remove() {
      }
    };
  }

  addEventListener(ev, fn) {
    this._listeners[ev] = fn;
  }

  setAttribute(name, value) {
    this.attributes[name] = String(value);
  }
}

const els = {};
const fmtButtons = [new El(), new El()];
fmtButtons[0].dataset.format = "3";
fmtButtons[1].dataset.format = "5";

global.window = {};
global.document = {
  querySelector(sel) {
    if (!els[sel]) els[sel] = new El();
    return els[sel];
  },
  querySelectorAll(sel) {
    return sel === "[data-format]" ? fmtButtons : [];
  },
};
global.performance = {now: () => Date.now()};

const data = JSON.parse(fs.readFileSync(
  path.join(ROOT, "data", "aggregates.json"), "utf8"));
global.window.__AGGREGATES__ = data;
global.Engine = require(path.join(ROOT, "engine", "engine.js")).Engine;

const appSrc = fs.readFileSync(path.join(__dirname, "app.js"), "utf8");
// app.js calls plan() at load with a 30 ms setTimeout.
eval(appSrc);

setTimeout(() => {
  const checks = [
    ["headline has big number", els["#headline"].innerHTML
      .includes("big-num")],
    ["headline shows 51.9% (C9 vs T1)", els["#headline"].innerHTML
      .includes("51.9%") || els["#headline"].innerHTML.includes("52.0%")],
    ["trajectory rendered", els["#trajectory"].innerHTML
      .includes("Series trajectory")],
    ["trajectory has bars", els["#trajectory"].innerHTML
      .includes("traj-bar")],
    ["5 game cards", (els["#games"].innerHTML.match(/game-card/g)
      || []).length === 5],
    ["projected markers", els["#games"].innerHTML.includes("projected")],
    ["draft value bars", els["#games"].innerHTML.includes("dvbar")],
    ["advice table", els["#advice"].innerHTML.includes("pick advice")],
    ["ban targets", els["#advice"].innerHTML.includes("Ban targets")],
    ["curve svg", els["#curve"].innerHTML.includes("<svg")],
    ["risk table", els["#risk"].innerHTML.includes("collapse risk")],
    ["depth bars", els["#risk"].innerHTML.includes("seg seg-")],
    ["pool editor", els["#pool-grid"].innerHTML.includes("chip")],
    ["pool chips carry aria-pressed", /<button\b[^>]*aria-pressed="(?:true|false)"/.test(els["#pool-grid"].innerHTML)],
    ["curve select carries aria-label", /<select\b[^>]*aria-label="[^"]+"/.test(els["#curve"].innerHTML)],
  ];
  let fail = 0;
  for (const [name, ok] of checks) {
    console.log((ok ? "PASS " : "FAIL ") + name);
    if (!ok) fail++;
  }
  console.log(fail === 0 ? "SMOKE OK" : `SMOKE FAILED (${fail})`);
  process.exit(fail === 0 ? 0 : 1);
}, 3000);
