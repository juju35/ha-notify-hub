// The panel's parts for the hub's extras: the journal's buttons (remind me later, the buttons given to send, resolve),
// images and answers; the Statistics tab; the inbox of "My notifications"; a person's language, "do not disturb" and
// own quiet hours; the voice announcements and the escalation steps.
import { nhpAvatar, nhpEsc, nhpFill, nhpIcon } from "./base.js";

// What a journal row ends with: Acknowledge and Later for a critical one waiting, the buttons given to send while it
// is open, else its status tag (with the button pressed, or "resolved").
export var nhxRowEnd = (e, t, tone, label) => {
  var open = ['delivered', 'pending', 'held', 'grouped', 'snoozed'].includes(e.status);
  var id = nhpEsc(e.id);
  var out = [];
  if (e.status === 'pending') {
    out.push(`<button class="btn" type="button" data-act="ack" data-id="${id}">${nhpEsc(t.ack)}</button>`);
    out.push(`<button class="btn" type="button" data-act="snooze" data-id="${id}" title="${nhpEsc(t.snooze_help)}">${nhpIcon('clock', 'ic xs')} ${nhpEsc(t.snooze)}</button>`);
  }
  if (open && !e.answer)
    (e.actions || []).forEach((b, i) => {
      if (!b.uri) out.push(`<button class="btn primary" type="button" data-act="press" data-id="${id}" data-index="${i}">${nhpEsc(b.title)}</button>`);
    });
  if (out.length) return `<span class="rowbtns">${out.join('')}</span>`;
  var text = e.answer ? `✓ ${e.answer.title}` : e.status === 'delivered' || e.status === 'acknowledged' ? '✓' : label || e.status;
  return `<span class="tag t-${tone}">${nhpEsc(text)}</span>`;
};

// Who an escalation step goes to: the person on call, the people named, the channels; everyone when it says nothing.
export var nhxStepWho = (panel, d, t, s) => {
  var name = (id) => (d.people || []).find((p) => p.entity_id === id)?.name || id;
  var who = [s.on_call ? `${t.on_call}${d.on_call ? ` (${d.on_call})` : ''}` : '', ...(s.people || []).map(name), ...(s.channels || []).map((c) => panel._channel(c))].filter(Boolean);
  return who.join(', ') || t.policy_all;
};

// Under the message: the escalation policy it follows and its next step, when it comes back, who pressed what.
export var nhxRowSub = (panel, d, e, t, when) => {
  var bits = [];
  if (e.policy) {
    bits.push(e.policy);
    var step = d.options?.escalation_policies?.[e.policy]?.[e.stage || 0];
    if (e.status === 'pending' && e.next && step) bits.push(nhpFill(t.policy_next, { who: nhxStepWho(panel, d, t, step), t: panel._at(e.next) }));
  }
  if (e.status === 'snoozed' && e.next) bits.push(nhpFill(t.back_at, { t: when(e.next) }));
  if (e.answer?.by) bits.push(nhpFill(t.answered_by, { b: e.answer.title, who: e.answer.by }));
  if (e.status === 'resolved' && e.replaced_by) bits.push(t.replaced);
  if (e.later?.length) bits.push(nhpFill(t.later_for, { n: e.later.length }));
  return bits.join(' · ');
};

// A Home Assistant image (a snapshot, a camera's picture) needs a signed path in an <img>: asked once (auth/sign_path),
// kept, and the page drawn again when it comes.
export var nhxSigned = (panel, url) => {
  if (!String(url).startsWith('/api/')) return url;
  panel._signed = panel._signed || new Map();
  var got = panel._signed.get(url);
  if (got === undefined && panel._hass?.callWS) {
    panel._signed.set(url, '');
    panel._hass
      .callWS({ type: 'auth/sign_path', path: url, expires: 86400 })
      .then((r) => {
        panel._signed.set(url, r.path);
        panel._render();
      })
      .catch(() => {});
  }
  return got || '';
};

export var nhxThumb = (panel, e) => {
  if (!e.image) return '';
  var src = nhxSigned(panel, e.image);
  return src ? `<img class="thumb" src="${nhpEsc(src)}" alt="" loading="lazy">` : '<span class="thumb"></span>';
};

// The Statistics tab: the period, four tiles, the notifications per day, the priorities, and the sources with their
// share — a noisy one gets a "Send to the digest" button.
export var nhxStats = (panel, s, t, dark) => {
  if (!s) return `<div class="empty">…</div>`;
  var days = [7, 30].map((n) => `<button type="button" class="chip${n === s.days ? ' on' : ''}" data-act="stats-days" data-days="${n}">${nhpEsc(nhpFill(t.st_days, { n }))}</button>`).join('');
  var tiles = [
    [t.st_total, s.total, s.total ? 'ok' : 'idle'],
    [t.st_critical, s.critical, s.critical ? 'warn' : 'idle'],
    [t.st_ack_rate, s.ack_rate == null ? '—' : `${s.ack_rate} %`, s.ack_rate == null ? 'idle' : s.ack_rate >= 90 ? 'ok' : 'bad'],
    [t.st_ack_time, s.ack_minutes == null ? '—' : `${s.ack_minutes} ${t.minutes}`, 'idle'],
  ]
    .map(([k, v, cls]) => `<div class="tile t-${cls}"><span class="n">${nhpEsc(v ?? 0)}</span><span class="k">${nhpEsc(k)}</span><span class="badge"></span></div>`)
    .join('');
  var top = Math.max(1, ...s.per_day.map((d) => d.count));
  var locale = panel._hass?.locale?.language || 'en';
  var label = (iso) => {
    try {
      return new Date(`${iso}T12:00:00`).toLocaleDateString(locale, s.days > 7 ? { day: 'numeric' } : { weekday: 'short' });
    } catch (_err) {
      return iso.slice(5);
    }
  };
  var bars = s.per_day
    .map((d) => `<div class="bar-col" title="${nhpEsc(`${d.day} · ${d.count}`)}"><span class="bar-n">${d.count || ''}</span><span class="sbar" style="height:${Math.round((110 * d.count) / top)}px"></span><span class="bar-k">${nhpEsc(label(d.day))}</span></div>`)
    .join('');
  var order = ['critical', 'alert', 'info', 'digest'];
  var total = Math.max(1, s.total);
  var split = order
    .filter((p) => s.priorities[p])
    .map((p) => `<span class="seg p-${p}" style="flex:${s.priorities[p]}" title="${nhpEsc(`${t[`pn_${p}`] || p} · ${s.priorities[p]}`)}"></span>`)
    .join('');
  var legend = order
    .filter((p) => s.priorities[p])
    .map((p) => `<span class="leg"><span class="lsw p-${p}"></span>${nhpEsc(t[`pn_${p}`] || p)} · ${s.priorities[p]} (${Math.round((100 * s.priorities[p]) / total)} %)</span>`)
    .join('');
  var rows = s.sources.length
    ? s.sources
        .map(
          (x) => `<div class="srow"><span class="sname">${nhpAvatar({ domain: x.domain, icon: x.icon, color: x.color }, dark, 'av sm')}<span>${nhpEsc(x.name)}</span></span>
          <span class="share"><span style="width:${x.share}%"></span></span><span class="cnt-n">${x.count} · ${x.share} %</span>
          ${x.suggest_digest ? `<button type="button" class="btn" data-act="to-digest" data-key="${nhpEsc(x.key)}" title="${nhpEsc(t.st_noisy_help)}">${nhpEsc(t.st_to_digest)}</button>` : x.quiet ? `<span class="muted">${nhpEsc(nhpFill(t.st_quiet, { n: x.quiet }))}</span>` : '<span></span>'}</div>`,
        )
        .join('')
    : `<div class="empty">${nhpEsc(t.empty)}</div>`;
  var noisy = s.sources.filter((x) => x.suggest_digest).length;
  return `<div class="chips">${days}${s.retention < s.days ? `<span class="muted">${nhpEsc(nhpFill(t.st_retention, { n: s.retention }))}</span>` : ''}</div>
    <div class="tiles">${tiles}</div>
    <div class="cols"><section class="col"><h2>${nhpEsc(t.st_per_day)}</h2><div class="card"><div class="bars">${bars}</div></div></section>
    <section class="col"><h2>${nhpEsc(t.st_priorities)}</h2><div class="card"><div class="split">${split || '<span class="seg empty-seg" style="flex:1"></span>'}</div><div class="legend">${legend}</div></div></section></div>
    <section class="col"><h2>${nhpEsc(t.st_sources)}</h2>${noisy ? `<p class="muted wrapline">${nhpEsc(nhpFill(t.st_noisy, { n: noisy }))}</p>` : ''}<div class="card">${rows}</div></section>`;
};

// "My notifications": what the person received, newest first, unread ones marked.
export var nhxInbox = (panel, m, t, when) => {
  var inbox = m.inbox || { items: [], unread: 0 };
  var list = inbox.items.length
    ? inbox.items
        .map((e) => {
          var tone = { critical: 'bad', alert: 'warn', info: 'info', digest: 'idle' }[e.priority] || 'ok';
          return `<div class="irow${e.unread ? ' unread' : ''}"><span class="udot"></span>${nhxThumb(panel, e)}<span class="txt"><span class="nm">${nhpEsc(e.title || e.message)}</span><span class="sub">${nhpEsc([e.title ? e.message : '', e.source, when(e.time)].filter(Boolean).join(' · '))}</span></span><span class="tag t-${tone}">${nhpEsc(t[`pn_${e.priority}`] || e.priority)}</span></div>`;
        })
        .join('')
    : `<div class="empty">${nhpEsc(t.inbox_empty)}</div>`;
  var head = inbox.unread
    ? `<div class="chips"><span class="muted">${nhpEsc(nhpFill(t.inbox_unread, { n: inbox.unread }))}</span><button type="button" class="btn" data-act="read">${nhpEsc(t.inbox_read)}</button></div>`
    : '';
  return `<section class="col"><h2>${nhpEsc(t.inbox)}</h2><div class="card">${head}<div class="inbox">${list}</div></div></section>`;
};

// A person's own settings, in the Routing tab's editor: their language, "do not disturb" entity, own quiet hours.
export var nhxPersonFields = (panel, p, d, t) => {
  var id = nhpEsc(p.entity_id);
  var langs = (d.languages || []).map((l) => `<option value="${nhpEsc(l)}"${l === p.language ? ' selected' : ''}>${nhpEsc(l)}</option>`).join('');
  var states = panel._hass?.states || {};
  var dnd = Object.keys(states)
    .filter((e) => /^(binary_sensor|input_boolean|switch|sensor)\./.test(e) && (/focus|dnd|disturb|sleep/i.test(e) || e.startsWith('input_boolean.') || e === p.dnd))
    .sort()
    .map((e) => `<option value="${nhpEsc(e)}"${e === p.dnd ? ' selected' : ''}>${nhpEsc(panel._entityName(e))}</option>`)
    .join('');
  var q = p.quiet || {};
  return `<div class="grid2"><label class="field"><span>${nhpEsc(t.p_language)}</span><select data-person-opt="languages" data-person="${id}"><option value="">${nhpEsc(t.p_language_auto)}</option>${langs}</select></label>
    <label class="field"><span>${nhpEsc(t.p_dnd)}</span><select data-person-opt="dnd" data-person="${id}"><option value="">${nhpEsc(t.sms_none)}</option>${dnd}</select></label></div>
    <div class="field"><span>${nhpEsc(t.p_quiet)}</span><div class="grid2"><input type="time" data-person-quiet="start" data-person="${id}" value="${nhpEsc(q.start || '')}" aria-label="${nhpEsc(t.quiet_start)}"><input type="time" data-person-quiet="end" data-person="${id}" value="${nhpEsc(q.end || '')}" aria-label="${nhpEsc(t.quiet_end)}"></div><small>${nhpEsc(t.p_quiet_help)}</small></div>`;
};

// What the person's line says about their own quiet: in "do not disturb", quiet hours, language.
export var nhxPersonTags = (p, t) => {
  var bits = [];
  if (p.quiet?.start) bits.push(`${nhpIcon('idle', 'ic xs')} ${nhpEsc(`${p.quiet.start}–${p.quiet.end}`)}`);
  if (p.dnd) bits.push(nhpEsc(t.p_dnd));
  if (p.language) bits.push(nhpEsc(p.language.toUpperCase()));
  return bits.map((b) => `<span class="chip static">${b}</span>`).join('');
};

// The escalation: with named policies, a line for the default one and one for each; else the steps (and who is on call)
// when set, else nothing (the hub's two delays, see the Routing tab).
export var nhxEscalation = (panel, d, t, opts) => {
  var steps = opts.escalation_steps || [];
  var policies = Object.entries(opts.escalation_policies || {});
  var chip = (s) => `<span class="chip static">${nhpEsc(nhxStepWho(panel, d, t, s))}</span>`;
  if (policies.length) {
    var [first, second] = opts.escalation_minutes || [5, 10];
    var base = steps.length ? steps : [{ after: first }, ...(opts.sms_service ? [{ after: Math.max(second - first, 0), channels: [opts.sms_service] }] : [])];
    var line = (name, hint, list) => `<div class="policy"><div class="pname"><span class="nm">${nhpEsc(name)}</span>${hint ? `<span class="muted">${nhpEsc(hint)}</span>` : ''}</div>
      <div class="chips">${list.map((s, i) => `<span class="muted">${i ? '+' : ''}${nhpEsc(s.after)} ${nhpEsc(t.minutes)} →</span>${chip(s)}`).join('')}</div></div>`;
    return `${line(t.policy_default, t.policy_default_hint, base)}${policies.map(([name, list]) => line(name, '', list)).join('')}<p class="muted wrapline">${nhpEsc(t.policy_help)}</p>`;
  }
  if (!steps.length) return '';
  var chips = steps.map((s) => `<span class="muted">→ ${nhpEsc(s.after)} ${nhpEsc(t.minutes)} →</span>${chip(s)}`).join('');
  return `<div class="chips"><span class="chip static">${nhpEsc(t.p_alert.split(' (')[0])}</span>${chips}</div><p class="muted wrapline">${nhpEsc(t.steps_help)}</p>`;
};

// The voice announcements: the speakers (lit when their room is occupied now), the engine and the priorities.
export var nhxVoice = (panel, d, t, opts) => {
  var speakers = opts.speakers || [];
  var now = new Set(d.speakers_now || []);
  var list = speakers.length
    ? speakers
        .map((s) => `<span class="chip static${now.has(s.speaker) ? ' live' : ''}">${nhpEsc(panel._entityName(s.speaker))}${s.presence ? ` · ${nhpEsc(panel._entityName(s.presence))}` : ''}</span>`)
        .join('')
    : `<span class="muted">${nhpEsc(t.voice_none)}</span>`;
  var pr = opts.tts_priorities || ['critical'];
  var boxes = ['critical', 'alert', 'info']
    .map((p) => `<label class="check"><input type="checkbox" data-tts="${p}"${pr.includes(p) ? ' checked' : ''}><span>${nhpEsc(t[`pn_${p}`] || p)}</span></label>`)
    .join('');
  var engines = (d.tts || []).map((e) => `<option value="${nhpEsc(e)}"${e === opts.tts_engine ? ' selected' : ''}>${nhpEsc(panel._entityName(e))}</option>`).join('');
  return `<div class="card form"><div class="chips">${list}</div><small>${nhpEsc(t.voice_help)}</small>
    <label class="field"><span>${nhpEsc(t.voice_engine)}</span><select data-key="tts_engine"><option value="">${nhpEsc(t.voice_auto)}</option>${engines}</select></label>
    <div class="field"><span>${nhpEsc(t.voice_priorities)}</span><div class="picker bare">${boxes}</div></div>
    <label class="field"><span>${nhpEsc(t.voice_volume)} (%)</span><input type="number" min="0" max="100" step="5" data-key="tts_volume" value="${nhpEsc(opts.tts_volume ?? '')}" placeholder="${nhpEsc(t.voice_volume_own)}"><small>${nhpEsc(t.voice_volume_help)}</small></label>
    ${panel._switch('tts_restore', t.voice_restore, opts.tts_restore !== false, t.voice_restore_help)}</div>`;
};

// The Rules tab's reminders and bursts.
export var nhxRules = (panel, o, t) => `<section class="col"><h2>${nhpEsc(t.rem_title)}</h2><div class="card form">
    <label class="field"><span>${nhpEsc(t.snooze_minutes)} (${nhpEsc(t.minutes)})</span><input type="number" min="1" max="1440" data-key="snooze_minutes" value="${nhpEsc(o.snooze_minutes ?? 30)}"><small>${nhpEsc(t.snooze_minutes_help)}</small></label>
    ${panel._switch('snooze_alerts', t.snooze_alerts, o.snooze_alerts !== false)}
    <div class="grid2"><label class="field"><span>${nhpEsc(t.burst_count)}</span><input type="number" min="0" max="100" data-key="burst_count" value="${nhpEsc(o.burst_count ?? 10)}"></label>
    <label class="field"><span>${nhpEsc(t.burst_minutes)} (${nhpEsc(t.minutes)})</span><input type="number" min="1" max="120" data-key="burst_minutes" value="${nhpEsc(o.burst_minutes ?? 5)}"></label></div>
    <small>${nhpEsc(t.burst_help)}</small>
    ${panel._saveBar(t)}</div></section>`;

export var NHX_STYLES = `
  .rowbtns { justify-self: end; display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 6px; }
  /* Same columns on every row (each row is its own grid): the last one fits Acknowledge + Later. */
  .row { grid-template-columns: 34px minmax(0, 2fr) minmax(0, 1fr) minmax(0, 1fr) 140px 200px; }
  @media (max-width: 760px) { .row { grid-template-columns: 34px minmax(0, 1fr) auto; } }
  .txt.withimg { display: grid; grid-template-columns: 44px minmax(0, 1fr); column-gap: 10px; align-items: center; }
  .txt.withimg .thumb { grid-row: span 3; }
  .thumb { width: 44px; height: 33px; border-radius: 6px; object-fit: cover; background: var(--secondary-background-color, rgba(127,127,127,.1)); }
  .extra { font-size: 12px; color: color-mix(in srgb, var(--c) 75%, var(--primary-text-color)); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  /* On a phone, the buttons go under the text, which gets the whole width. */
  @media (max-width: 600px) { .row > .rowbtns { grid-column: 2 / -1; justify-self: start; justify-content: flex-start; } .extra { white-space: normal; } }
  .policy { display: flex; flex-direction: column; gap: 8px; padding-bottom: 12px; border-bottom: 1px solid var(--divider-color, rgba(127,127,127,.12)); }
  .policy + .policy { padding-top: 2px; }
  .pname { display: flex; align-items: baseline; gap: 8px; min-width: 0; }
  .bars { display: flex; align-items: stretch; gap: 6px; height: 150px; }
  .bar-col { flex: 1; min-width: 0; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; gap: 4px; }
  .sbar { flex: none; width: 100%; max-width: 34px; min-height: 2px; border-radius: 6px 6px 2px 2px; background: color-mix(in srgb, var(--accent) 70%, transparent); }
  .bar-n { font-size: 11px; font-weight: 600; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
  .bar-k { font-size: 11px; color: var(--secondary-text-color); white-space: nowrap; }
  .split { display: flex; height: 14px; border-radius: 999px; overflow: hidden; gap: 2px; }
  .seg.p-critical, .lsw.p-critical { background: var(--bad); } .seg.p-alert, .lsw.p-alert { background: var(--warn); }
  .seg.p-info, .lsw.p-info { background: var(--info); } .seg.p-digest, .lsw.p-digest { background: var(--idle); }
  .empty-seg { background: var(--divider-color, rgba(127,127,127,.2)); }
  .legend { display: flex; flex-wrap: wrap; gap: 8px 16px; font-size: 12px; color: var(--secondary-text-color); }
  .leg { display: inline-flex; align-items: center; gap: 6px; } .leg .lsw { width: 10px; height: 10px; border-radius: 3px; }
  .srow { display: grid; grid-template-columns: minmax(0, 1.4fr) minmax(0, 2fr) 90px 180px; align-items: center; gap: 12px; padding: 4px 0; }
  .srow + .srow { border-top: 1px solid var(--divider-color, rgba(127,127,127,.12)); padding-top: 8px; }
  .sname { display: inline-flex; align-items: center; gap: 8px; min-width: 0; font-size: 13px; font-weight: 600; }
  .sname span:last-child { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .share { height: 8px; border-radius: 999px; background: var(--secondary-background-color, rgba(127,127,127,.12)); overflow: hidden; }
  .share span { display: block; height: 100%; border-radius: 999px; background: var(--accent); }
  .cnt-n { font-size: 12px; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; text-align: right; }
  .srow > :last-child { justify-self: end; }
  @media (max-width: 600px) { .srow { grid-template-columns: minmax(0, 1fr) 70px; } .srow .share { display: none; } .srow > :last-child { grid-column: 1 / -1; justify-self: start; } }
  .inbox { display: flex; flex-direction: column; }
  .irow { display: flex; align-items: center; gap: 10px; padding: 8px 0; } .irow + .irow { border-top: 1px solid var(--divider-color, rgba(127,127,127,.12)); }
  .udot { flex: none; width: 8px; height: 8px; border-radius: 50%; background: transparent; }
  .irow.unread .udot { background: var(--accent); } .irow.unread .nm { font-weight: 700; } .irow:not(.unread) .nm { font-weight: 500; }
  .irow .txt { flex: 1; }
  .chip.live { color: color-mix(in srgb, var(--ok) 70%, var(--primary-text-color)); background: color-mix(in srgb, var(--ok) 16%, transparent); }
  .cnt-badge { display: inline-grid; place-items: center; min-width: 18px; height: 18px; padding: 0 5px; margin-left: 6px; border-radius: 999px; font-size: 11px; color: #fff; background: var(--accent); vertical-align: 1px; }
`;
