// A notification that comes in leaves the rows of the journal already there alone: their nodes (so their pictures) and the
// focus. In a real browser: Chrome, skipped without it but not in CI.
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { test } from "node:test";

const executablePath = process.env.CHROMIUM_PATH || "/usr/bin/google-chrome";
if (process.env.CI && !existsSync(executablePath)) throw new Error(`No browser at ${executablePath}`);
const browser = existsSync(executablePath) ? await (await import("playwright-core")).chromium.launch({ executablePath }) : null;
test.after(() => browser?.close());
const source = readFileSync(new URL("../custom_components/notify_hub/frontend/notify-hub-panel.js", import.meta.url), "utf8");

test("a notification that comes in keeps the journal's rows and the focus", { skip: !browser && "no Chrome" }, async () => {
  const page = await browser.newPage();
  await page.setContent("<!doctype html><body></body>");
  await page.addScriptTag({ content: source });
  const out = await page.evaluate(async () => {
    const entry = (n) => ({ id: `e${n}`, time: "2026-11-20T17:00:00Z", title: `Title ${n}`, message: "Text", status: "sent", priority: "info", source: `Source ${n}`, source_key: `s${n}`, people: ["Alex"] });
    // The journal keeps so many entries: the oldest goes when one comes
    let recent = [5, 4, 3, 2, 1].map(entry);
    const el = document.createElement("notify-hub-panel");
    el._tab = "journal";
    document.body.append(el);
    el.hass = { language: "en", locale: { language: "en" }, user: { is_admin: true }, states: {}, themes: {}, callWS: async () => ({ counts: { sent_today: recent[0].id }, recent, sources: [], people: [], options: {}, inbox: {} }) };
    await new Promise((done) => setTimeout(done, 100));
    const root = el.shadowRoot;
    const rows = () => [...root.querySelectorAll(".list > .row")];
    const [first, , third] = rows();
    const button = third.querySelector("button");
    button.focus();
    recent = [entry(6), ...recent.slice(0, 4)];
    await el._load();
    const patched = root.querySelector(".wrap").innerHTML;
    const kept = [rows()[1] === first, rows()[3] === third, root.activeElement === button];
    el._parts.delete(".wrap");
    el._render();
    return { titles: rows().map((r) => r.querySelector(".nm").textContent), kept, same: patched === root.querySelector(".wrap").innerHTML };
  });
  assert.deepEqual(out, { titles: [6, 5, 4, 3, 2].map((n) => `Title ${n}`), kept: [true, true, true], same: true });
  await page.close();
});
