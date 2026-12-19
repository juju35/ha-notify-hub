// The Settings tab's migration assistant, and the "View as" picker of "My notifications" (administrators).
import { nhpEsc, nhpFill } from "./base.js";

// The migration assistant: Find lists each automation or script step that sends to a phone directly, with the step
// the hub would use; the steps ticked are rewritten (after a copy of the file, see migration.py).
export var nhmMigration = (panel, t) => {
  var m = panel._mig;
  var intro = `<p class="muted wrapline">${nhpEsc(t.mig_help)}</p>`;
  var find = `<button type="button" class="btn" data-act="mig-scan"${m?.busy ? ' disabled' : ''}>${nhpEsc(m ? t.mig_rescan : t.mig_scan)}</button>`;
  if (!m || !m.items) return `<div class="card form">${intro}<div class="actions">${find}</div></div>`;
  var ready = m.items.filter((i) => !i.reason);
  var rows = m.items.length
    ? m.items
        .map((i) => {
          var head = `<span class="txt"><span class="nm">${nhpEsc(i.alias)}</span><span class="sub">${nhpEsc(i.entity_id || `${i.kind}: ${i.config_id}`)}</span></span>`;
          var pick = i.reason
            ? `<span class="tag t-idle">${nhpEsc(t[`mig_r_${i.reason}`] || i.reason)}</span>`
            : `<label class="check"><input type="checkbox" data-mig="${nhpEsc(i.id)}"${m.picked.has(i.id) ? ' checked' : ''}><span>${nhpEsc(t.mig_pick)}</span></label>`;
          var diff = i.after
            ? `<div class="mig-diff"><div><span class="mig-k">${nhpEsc(t.mig_before)}</span><pre>${nhpEsc(i.before)}</pre></div><div><span class="mig-k">${nhpEsc(t.mig_after)}</span><pre>${nhpEsc(i.after)}</pre></div></div>`
            : `<pre>${nhpEsc(i.before)}</pre>`;
          return `<div class="mig-row"><div class="phead">${head}${pick}</div>${diff}</div>`;
        })
        .join('')
    : (m.unreadable || []).length
      ? ''
      : `<div class="empty">${nhpEsc(t.mig_none)}</div>`;
  var count = m.items.length ? `<span class="muted">${nhpEsc(nhpFill(t.mig_found, { n: m.items.length, k: ready.length }))}</span>` : '';
  var apply = ready.length
    ? `<button type="button" class="btn primary" data-act="mig-apply"${m.picked.size && !m.busy ? '' : ' disabled'}>${nhpEsc(nhpFill(t.mig_apply, { n: m.picked.size }))}</button>`
    : '';
  var unreadable = (m.unreadable || []).length ? `<p class="muted wrapline">${nhpEsc(nhpFill(t.mig_unreadable, { f: m.unreadable.join(', ') }))}</p>` : '';
  var done = m.done ? `<p class="muted wrapline">${nhpEsc(nhpFill(t.mig_done, { n: m.done.applied.length, f: m.done.backups.join(', ') || '—' }))}</p>` : '';
  return `<div class="card form">${intro}<div class="chips">${count}</div>${unreadable}${rows}${done}<div class="actions">${find}${apply}</div></div>`;
};

// The person whose "My notifications" an administrator opens: themselves (empty), or anyone.
export var nhmViewAs = (panel, t) => {
  if (!panel._admin()) return '';
  var people = (panel._data?.people || []).filter((p) => !p.excluded || p.entity_id === panel._viewAs);
  if (!people.length) return '';
  var options = people
    .map((p) => `<option value="${nhpEsc(p.entity_id)}"${p.entity_id === panel._viewAs ? ' selected' : ''}>${nhpEsc(p.name)}</option>`)
    .join('');
  var note = panel._viewAs ? `<small>${nhpEsc(t.view_as_help)}</small>` : '';
  return `<div class="card form viewas"><label class="field"><span>${nhpEsc(t.view_as)}</span><select data-view-as="1"><option value="">${nhpEsc(t.view_as_me)}</option>${options}</select></label>${note}</div>`;
};

export var NHM_STYLES = `
  .mig-row { display: flex; flex-direction: column; gap: 8px; padding: 10px 0; }
  .mig-row + .mig-row { border-top: 1px solid var(--divider-color, rgba(127,127,127,.12)); }
  .mig-row .phead .txt { flex: 1; min-width: 0; }
  .mig-diff { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
  @media (max-width: 760px) { .mig-diff { grid-template-columns: minmax(0, 1fr); } }
  .mig-k { display: block; font-size: 11px; font-weight: 600; color: var(--secondary-text-color); margin-bottom: 4px; }
  .mig-row pre, .srcform textarea { margin: 0; padding: 8px 10px; border-radius: 10px; font: 12px/1.45 var(--code-font-family, ui-monospace, monospace);
    white-space: pre-wrap; word-break: break-word; color: var(--primary-text-color); border: 1px solid var(--divider-color, rgba(127,127,127,.35));
    background: color-mix(in srgb, var(--secondary-background-color, #f5f5f5) 60%, transparent); }
  .srcform textarea { min-height: 96px; resize: vertical; }
  .viewas { margin-bottom: 16px; max-width: 420px; }
`;
