// ── What is drawn stays ──
// The markup of a part of the panel changed: only what shows something else is written, so the rest keeps its focus, its
// selected text and its pictures. The markup drawn before is compared with the new one, never with the page.

// What a control acts on: another machine, another action is another control, never the same one relabelled.
const nhpIdentity = (el) => ['data-item', 'data-id', 'data-key', 'data-action', 'data-act', 'data-press', 'data-entity'].map((name) => el.getAttribute(name)).join('|');
const nhpAlike = (a, b) => a.nodeName === b.nodeName && (a.nodeType !== 1 || nhpIdentity(a) === nhpIdentity(b));
// A node of the page shown: the detached one has pictures not loaded.
const nhpShown = (node) => document.importNode(node, true);

const nhpChildren = (live, was, next) => {
  const [now, before, after] = [live, was, next].map((el) => [...el.childNodes]);
  // Not as it was drawn any more: written whole
  if (now.length !== before.length || now.some((n, i) => n.nodeName !== before[i].nodeName)) {
    live.replaceChildren(...after.map(nhpShown));
    return;
  }
  // The elements that show the same, in order, stay: a row that comes first does not move the others
  const pairs = [];
  let from = 0;
  after.forEach((node, i) => {
    if (node.nodeType !== 1) return;
    const j = before.findIndex((old, at) => at >= from && old.isEqualNode(node));
    if (j < 0) return;
    pairs.push([j, i]);
    from = j + 1;
  });
  pairs.push([before.length, after.length]);
  let [b, a] = [0, 0];
  for (const [j, i] of pairs) {
    const same = j - b === i - a && before.slice(b, j).every((old, n) => nhpAlike(old, after[a + n]));
    if (same) for (let n = 0; n < j - b; n++) nhpPatch(now[b + n], before[b + n], after[a + n]);
    else {
      const at = now[j] || null;
      for (const old of now.slice(b, j)) old.remove();
      for (const node of after.slice(a, i)) live.insertBefore(nhpShown(node), at);
    }
    [b, a] = [j + 1, i + 1];
  }
};

const nhpPatch = (live, was, next) => {
  if (was.isEqualNode(next)) return;
  if (live.nodeType !== 1) {
    live.nodeValue = next.nodeValue;
    return;
  }
  // A picture or a field: one for another
  if (['img', 'input', 'select', 'textarea'].includes(live.localName)) {
    live.replaceWith(nhpShown(next));
    return;
  }
  for (const { name, value } of next.attributes) if (was.getAttribute(name) !== value) live.setAttribute(name, value);
  for (const { name } of was.attributes) if (!next.hasAttribute(name)) live.removeAttribute(name);
  // Only its attributes differ: what an element put in itself stays (an icon draws itself again)
  if (was.childNodes.length === next.childNodes.length && [...was.childNodes].every((n, i) => n.isEqualNode(next.childNodes[i]))) return;
  nhpChildren(live, was, next);
};

/** `el`, drawn from the markup `was`, brought to `html`. */
export const nhpPatchHtml = (el, was, html) => {
  const [before, after] = [was, html].map((text) => {
    const box = document.createElement('template');
    box.innerHTML = text;
    return box.content;
  });
  nhpChildren(el, before, after);
};
