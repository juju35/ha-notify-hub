// ha-* charter: no filled button in the card and the panel (an outline on a see-through face; the main action with an
// accent outline, a danger with a red one; the picked filter outlined, not filled), list tiles with a 10 px radius.
import assert from "node:assert/strict";
import { test } from "node:test";
import { bundle } from "../scripts/bundle.mjs";

const card = bundle("src/notify-hub-card/index.js");
const panel = bundle("src/notify-hub-panel/index.js");
// The declarations of every CSS rule with this exact selector at the start of a line.
const rule = (css, sel) =>
  [...css.matchAll(new RegExp(`(?:^|\\n)[ \\t]*${sel.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")} ?\\{([^}]*)\\}`, "g"))].map((m) => m[1]).join(";");
const NEUTRAL = /border: 1px solid color-mix\(in srgb, var\(--primary-text-color, #212121\) 18%, transparent\)/;

test("charter: no filled button", () => {
  for (const [css, sel] of [[card, ".btn"], [panel, ".btn"], [panel, ".btn.primary"], [panel, ".btn.danger"], [panel, ".chip"], [panel, ".chip.on"], [panel, '.pf-pill[aria-selected="true"]'], [panel, ".pf-acts > .on"]]) {
    assert.ok(rule(css, sel), `${sel} is styled`);
    assert.doesNotMatch(rule(css, sel).replace(/background: transparent;?/, ""), /background/, sel);
  }
  for (const css of [card, panel]) {
    assert.match(rule(css, ".btn"), NEUTRAL);
    assert.match(rule(css, ".btn"), /border-radius: 18px/);
  }
  assert.match(rule(panel, ".chip"), NEUTRAL);
  for (const sel of [".btn.primary", ".btn.danger", ".chip.on"]) assert.match(rule(panel, sel), / 60%, transparent\)/, sel);
});

test("charter: list tiles with a 10 px radius", () => {
  assert.match(rule(card, ".row"), /border-radius: 10px/);
  assert.match(rule(card, ".tile"), /border-radius: 10px/);
  assert.match(rule(panel, ".row"), /border-radius: 10px/);
});
