import assert from "node:assert/strict";
import { test } from "node:test";
import { nhxEscalation, nhxRowSub } from "../src/notify-hub-panel/extras.js";
import en from "../src/notify-hub-panel/i18n/en.js";

const panel = { _channel: (id) => id.replace("notify.", ""), _at: () => "18:06" };
const policies = { household: [{ after: 2 }, { after: 5, channels: ["notify.sms"] }], server: [{ after: 5, people: ["person.alex"] }] };
const d = { people: [{ entity_id: "person.alex", name: "Alex" }], options: { escalation_policies: policies } };
const words = (html) => html.replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim();

test("Routing: one line per policy, the default one first", () => {
  const text = words(nhxEscalation(panel, d, en, { ...d.options, escalation_minutes: [5, 10], sms_service: "notify.sms" }));
  assert.ok(text.startsWith("Default when no policy is given 5 min → Everyone +5 min → sms household 2 min → Everyone +5 min → sms server 5 min → Alex"), text);
  assert.equal(nhxEscalation(panel, d, en, {}), "");
});

test("Journal: the policy and its next step while it waits", () => {
  const sub = (e) => nhxRowSub(panel, d, e, en, () => "Nov 20, 18:06");
  assert.equal(sub({ status: "pending", policy: "household", stage: 1, next: "x" }), "household · next: sms at 18:06");
  assert.equal(sub({ status: "pending", policy: "household", stage: 2 }), "household");
  assert.equal(sub({ status: "acknowledged", policy: "server", stage: 0 }), "server");
  assert.equal(sub({ status: "pending", policy: "gone", stage: 0, next: "x" }), "gone");
  assert.equal(sub({ status: "pending", stage: 0, next: "x" }), "");
});
