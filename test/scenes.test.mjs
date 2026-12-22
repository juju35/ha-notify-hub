// The header's scenes: one per tab of the panel, the panel's Journal one on the card, and what they show of the state.
import assert from "node:assert/strict";
import { test } from "node:test";
import vm from "node:vm";
import { bundle } from "../scripts/bundle.mjs";

const load = (entry) => {
  class El {}
  const ctx = vm.createContext({ HTMLElement: El, customElements: { get: () => true, define() {} }, document: { querySelector: () => null }, URL, location: { href: "http://x/" }, addEventListener() {} });
  ctx.window = ctx;
  vm.runInContext(bundle(entry), ctx);
  return ctx;
};
const panel = load("src/notify-hub-panel/index.js");
const STATS = { per_day: [4, 0, 2, 8, 1, 3, 6].map((count, i) => ({ day: `2026-12-0${i + 1}`, count })), priorities: { critical: 1, info: 3 } };
const count = (text, part) => text.split(part).length - 1;

test("each tab has its own scene, day and night", () => {
  const drawn = panel.NHP_TABS.flatMap((tab) => [false, true].map((night) => panel.nhpScene(tab, night, "ok", STATS).scene));
  assert.equal(new Set(drawn).size, 2 * panel.NHP_TABS.length);
  for (const svg of drawn) {
    assert.doesNotMatch(svg, /undefined|NaN|\[object/);
    const ids = [...svg.matchAll(/ id="([^"]+)"/g)].map((m) => m[1]);
    assert.equal(new Set(ids).size, ids.length);
    for (const [, id] of svg.matchAll(/url\(#([^)]+)\)/g)) assert.ok(ids.includes(id), id);
  }
});

test("the beacon only on a critical one waiting, the z's only in the quiet hours", () => {
  for (const tab of panel.NHP_TABS)
    for (const tone of ["ok", "bad", "idle"]) {
      const { scene } = panel.nhpScene(tab, false, tone, STATS);
      assert.equal(scene.includes("#ff5a4f"), tone === "bad", `${tab} ${tone}`);
      assert.equal(scene.includes("nhs-z0"), tone === "idle", `${tab} ${tone}`);
    }
});

test("Statistics draws the last seven days, and nothing before its data is in", () => {
  const letters = (stats) => count(panel.nhpScene("stats", false, "ok", stats).scene, 'height="5.6"');
  assert.equal(letters(STATS), 3 + 0 + 2 + 6 + 1 + 3 + 5);
  assert.equal(letters(null), 0);
  assert.equal(letters({ per_day: [{ count: 50 }, ...STATS.per_day], priorities: {} }), letters(STATS));
  assert.match(panel.nhpScene("stats", false, "ok", STATS).scene, /stroke="#ef4444"[^>]*stroke-dasharray="25\.00 100"/);
});

test("the card and the panel load in one page", () => {
  assert.doesNotThrow(() => vm.runInContext(bundle("src/notify-hub-card/index.js"), panel));
});
