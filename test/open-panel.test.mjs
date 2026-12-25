// The card's header button: the panel on the Journal, on My notifications for the user's own card and for a user who
// is not an administrator (their only tab), nothing without the panel.
import assert from "node:assert/strict";
import { test } from "node:test";
import vm from "node:vm";
import { bundle } from "../scripts/bundle.mjs";

const context = {
  HTMLElement: class {},
  customElements: { get: () => undefined, define() {}, whenDefined: async () => {} },
  document: { querySelector: () => null, createElement: () => ({}) },
  console: { info() {} },
};
context.window = context;
vm.createContext(context);
vm.runInContext(bundle("src/notify-hub-card/index.js"), context);
const t = { open_panel: "Open the panel" };
const panels = { "notify-hub": {} };
const href = (hass, config = {}) => context.nhOpenPanel(hass, config, t).match(/href="([^"]*)"/)?.[1];

test("the panel opens on the tab of the card and of the user", () => {
  assert.equal(href({ panels, user: { is_admin: true } }), "/notify-hub?tab=journal");
  assert.equal(href({ panels, user: { is_admin: true } }, { mine: true }), "/notify-hub?tab=mine");
  assert.equal(href({ panels, user: { is_admin: false } }), "/notify-hub?tab=mine");
});

test("no button without the panel", () => {
  assert.equal(context.nhOpenPanel({ panels: {} }, {}, t), "");
  assert.equal(context.nhOpenPanel({}, {}, t), "");
});
