/**
 * notify-hub-card — the notifications of the house handled by Notify Hub: an illustrated header (letters flying down
 * the street into the mailbox, a beacon on an alert, night with the dark theme) with the state of the hub, the counts (sent today, waiting for the
 * digest, held by the quiet hours, critical to acknowledge) and the latest notifications, a critical one with its
 * Acknowledge button, each with its source (the integration's logo, or the icon and color set for it in the panel).
 * Reads the hub's "Critical to acknowledge" sensor (its `notify_hub` attribute). With `mine: true`, the notifications
 * the person linked to the user received instead, the unread ones marked (the hub's notify_hub/mine command).
 * Served and added to the dashboard resources by the integration.
 * https://github.com/juju35/ha-notify-hub
 */
import { pickerDefine } from "./card-picker.js";
import { NHS_CSS, NHS_JOURNAL_FLOOR, nhsFloor, nhsJournal, nhsKit, nhsSvg } from "../scene/scene.js";
import { NH_CARD_I18N } from "./i18n/nh-card-i18n.js";

export var NOTIFY_HUB_CARD_VERSION = '1.10.0';


export var NH_DEFAULTS = { rows: 4, illustration_theme: 'auto', animations: true, mine: false };
// The tone of each status: the dot, the line under the message and the header.
export var NH_TONES = {
  snoozed: 'info',
  resolved: 'ok',
  burst: 'idle',
  delivered: 'ok',
  acknowledged: 'ok',
  pending: 'bad',
  held: 'idle',
  grouped: 'warn',
  duplicate: 'info',
  nobody: 'bad',
  failed: 'bad',
  offline: 'warn',
  muted: 'idle',
  unsubscribed: 'idle',
};
export var NH_ICONS = {
  open: 'M14,3V5H17.59L7.76,14.83L9.17,16.24L19,6.41V10H21V3M19,19H5V5H12V3H5C3.89,3 3,3.9 3,5V19A2,2 0 0,0 5,21H19A2,2 0 0,0 21,19V12H19V19Z',
  bell: 'M21,19V20H3V19L5,17V11C5,7.9 7.03,5.17 10,4.29C10,4.19 10,4.1 10,4A2,2 0 0,1 12,2A2,2 0 0,1 14,4C14,4.1 14,4.19 14,4.29C16.97,5.17 19,7.9 19,11V17L21,19M14,21A2,2 0 0,1 12,23A2,2 0 0,1 10,21',
  ok: 'M21,7L9,19L3.5,13.5L4.91,12.09L9,16.17L19.59,5.59L21,7Z',
  bad: 'M13,14H11V10H13M13,18H11V16H13M1,21H23L12,2L1,21Z',
  warn: 'M19,15H15A3,3 0 0,1 12,18A3,3 0 0,1 9,15H5V5H19M19,3H5C3.89,3 3,3.9 3,5V19A2,2 0 0,0 5,21H19A2,2 0 0,0 21,19V5A2,2 0 0,0 19,3Z',
  idle: 'M17.75,4.09L15.22,6.03L16.13,9.09L13.5,7.28L10.87,9.09L11.78,6.03L9.25,4.09L12.44,4L13.5,1L14.56,4L17.75,4.09M21.25,11L19.61,12.25L20.2,14.23L18.5,13.06L16.8,14.23L17.39,12.25L15.75,11L17.81,10.95L18.5,9L19.19,10.95L21.25,11M18.97,15.95C19.8,15.87 20.69,17.05 20.16,17.8C19.84,18.25 19.5,18.67 19.08,19.07C15.17,23 8.84,23 4.94,19.07C1.03,15.17 1.03,8.83 4.94,4.93C5.34,4.53 5.76,4.17 6.21,3.85C6.96,3.32 8.14,4.21 8.06,5.04C7.79,7.9 8.75,10.87 10.95,13.06C13.14,15.26 16.1,16.22 18.97,15.95Z',
  info: 'M19,21H8V7H19M19,5H8A2,2 0 0,0 6,7V21A2,2 0 0,0 8,23H19A2,2 0 0,0 21,21V7A2,2 0 0,0 19,5M16,1H4A2,2 0 0,0 2,3V17H4V3H16V1Z',
};

export var nhEsc = (s) =>
  String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
export var nhIcon = (name, cls) => `<svg class="${cls || 'ic'}" viewBox="0 0 24 24" aria-hidden="true"><path d="${NH_ICONS[name] || ''}"/></svg>`;
export var nhLang = (hass, config) => {
  var raw = String(config?.language || hass?.locale?.language || hass?.language || 'en');
  if (NH_CARD_I18N[raw]) return raw;
  var base = raw.split('-')[0];
  return NH_CARD_I18N[base] ? base : 'en';
};
// A notification's source: its icon (mdi:) set in the panel, else its integration's brand logo, tinted with its color.
export var nhSource = (look, dark) => {
  if (!look?.name) return '';
  var style = look.color ? ` style="--sc:${nhEsc(look.color)}"` : '';
  var mark = look.icon
    ? `<ha-icon icon="${nhEsc(look.icon)}"></ha-icon>`
    : look.domain
      ? `<img src="https://brands.home-assistant.io/_/${encodeURIComponent(look.domain)}/${dark ? 'dark_' : ''}icon.png" alt="" loading="lazy" referrerpolicy="no-referrer">`
      : '';
  return `<span class="src${look.color ? ' tinted' : ''}"${style}>${mark}<span>${nhEsc(look.name)}</span></span>`;
};
export var nhFill = (text, values) => String(text).replace(/\{(\w+)\}/g, (m, k) => (values[k] == null ? m : values[k]));
// The hub's sensor: the one carrying the `notify_hub` attribute. The last one found is checked first, so the states
// are only scanned again when it is gone (a scan of every state on each update cost a lot on large installs).
export var nhFound = '';
export var nhFind = (hass) => {
  var states = hass?.states || {};
  if (nhFound && states[nhFound]?.attributes?.notify_hub) return nhFound;
  nhFound = Object.keys(states).find((id) => id.startsWith('sensor.') && states[id]?.attributes?.notify_hub) || '';
  return nhFound;
};

// The round button of the header that opens the panel: on My notifications for the user's own card and for a user who is
// not an administrator (their only tab), else on the Journal. Nothing without the panel: Home Assistant leaves out of
// `hass.panels` the ones the user cannot open.
export var nhOpenPanel = (hass, config, t) => {
  if (!hass?.panels?.['notify-hub']) return '';
  var tab = config?.mine || hass.user?.is_admin === false ? 'mine' : 'journal';
  return `<a class="open-panel" href="/notify-hub?tab=${tab}" title="${nhEsc(t.open_panel)}" aria-label="${nhEsc(t.open_panel)}">${nhIcon('open')}</a>`;
};

// In-place patching of the card's DOM (same approach as ha-flight-board-card): kept nodes keep their size, their
// running animations and their focus, so a state update never collapses the card for a frame (which made the
// sections grid reflow and the page scroll by itself). Children with a `data-key` are matched by key.
export var nhPatchAttrs = (cur, next) => {
  for (var { name } of [...cur.attributes]) if (!next.hasAttribute(name)) cur.removeAttribute(name);
  for (var { name: n, value } of next.attributes) if (cur.getAttribute(n) !== value) cur.setAttribute(n, value);
};
export var nhKey = (n) => (n.nodeType === 1 ? n.getAttribute('data-key') : null);
export var nhPatchChildren = (cur, next) => {
  var old = [...cur.childNodes];
  var fresh = [...next.childNodes];
  var byKey = new Map();
  for (var o of old) {
    var k = nhKey(o);
    if (k !== null && !byKey.has(k)) byKey.set(k, o);
  }
  var used = new Set();
  fresh.forEach((n, i) => {
    var key = nhKey(n);
    var match = key !== null ? byKey.get(key) : old[i];
    if (!match || match.nodeType !== n.nodeType || match.nodeName !== n.nodeName || used.has(match) || (key === null && nhKey(match) !== null)) match = null;
    var ref = cur.childNodes[i] ?? null;
    if (!match) {
      cur.insertBefore(n, ref);
      return;
    }
    used.add(match);
    if (match !== ref) cur.insertBefore(match, ref);
    if (n.nodeType === 1) {
      nhPatchAttrs(match, n);
      nhPatchChildren(match, n);
    } else if (match.nodeValue !== n.nodeValue) match.nodeValue = n.nodeValue;
  });
  while (cur.childNodes.length > fresh.length) cur.removeChild(cur.lastChild);
};
export var nhMorph = (root, html) => {
  var tpl = document.createElement('template');
  tpl.innerHTML = html;
  nhPatchChildren(root, tpl.content);
};

export class NotifyHubCard extends HTMLElement {
  static getConfigElement() {
    return document.createElement('notify-hub-card-editor');
  }

  static getStubConfig() {
    return {};
  }

  setConfig(config) {
    this._config = Object.assign({}, NH_DEFAULTS, config || {});
    if (this._hass && this._config.mine && !this._mine) this._loadMine();
    if (this._hass) this._render();
  }

  set hass(hass) {
    this._hass = hass;
    var id = this._config?.entity || nhFind(hass);
    var st = id ? hass.states[id] : undefined;
    // Only the hub's sensor, the theme and the language matter: any other entity changing leaves the card untouched.
    // The sensor object is compared first (Home Assistant keeps it when it does not change), then its content.
    var panel = !!hass.panels?.['notify-hub'];
    if (st === this._st && panel === this._panel && hass.themes?.darkMode === this._dark && hass.locale?.language === this._lang) return;
    this._st = st;
    this._panel = panel;
    this._dark = hass.themes?.darkMode;
    this._lang = hass.locale?.language;
    var sig = JSON.stringify([st?.state, st?.attributes, this._dark, this._lang, panel, this._config]);
    if (sig === this._sig) return;
    this._sig = sig;
    if (this._config?.mine) this._loadMine();
    this._render();
  }

  connectedCallback() {
    // The "3 min" ages move on by themselves: patched in place once a minute (text only, nothing rebuilt).
    clearInterval(this._tick);
    this._tick = setInterval(() => this._render(), 60000);
    if (this._hass) this._render();
  }

  disconnectedCallback() {
    clearInterval(this._tick);
    this._tick = null;
  }

  getCardSize() {
    return 3 + Math.min(Number(this._config?.rows) || 4, 8);
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  _t() {
    var lang = nhLang(this._hass, this._config);
    return Object.assign({}, NH_CARD_I18N.en, NH_CARD_I18N[lang]);
  }

  _night() {
    var theme = this._config.illustration_theme;
    if (theme === 'day') return false;
    if (theme === 'night') return true;
    return !!this._hass?.themes?.darkMode;
  }

  _ago(iso, t) {
    var minutes = Math.round((Date.now() - Date.parse(iso)) / 60000);
    if (!Number.isFinite(minutes) || minutes < 1) return t.ago_now;
    if (minutes < 60) return nhFill(t.ago_min, { n: minutes });
    var lang = nhLang(this._hass, this._config);
    if (minutes < 24 * 60) return nhFill(t.ago_h, { n: Math.round(minutes / 60) });
    try {
      return new Date(iso).toLocaleDateString(lang, { day: 'numeric', month: 'short' });
    } catch (_err) {
      return new Date(iso).toLocaleDateString();
    }
  }

  // `mine: true`: the user's own inbox, fetched again at each change of the hub's sensor.
  async _loadMine() {
    try {
      this._mine = await this._hass.callWS({ type: 'notify_hub/mine' });
    } catch (_err) {
      this._mine = null;
    }
    this._render();
  }

  // A snapshot or a camera picture of Home Assistant needs a signed path in an <img> (auth/sign_path), asked once.
  _signedSrc(url) {
    if (!String(url).startsWith('/api/')) return url;
    this._paths = this._paths || {};
    if (!(url in this._paths)) {
      this._paths[url] = '';
      this._hass
        ?.callWS?.({ type: 'auth/sign_path', path: url, expires: 86400 })
        .then((res) => {
          this._paths[url] = res.path;
          this._render();
        })
        .catch(() => {});
    }
    return this._paths[url];
  }

  _rows(t, rows, sources) {
    return rows.length
      ? rows
          .map((e) => {
            var tn = NH_TONES[e.status] || 'ok';
            var name = e.title || e.message;
            var sub = [t[`st_${e.status}`] || e.status, this._ago(e.time, t)].join(' · ');
            var look = sources[e.source_key] || (e.source ? { name: e.source, domain: e.domain } : null);
            var who = (e.people || []).join(', ');
            var id = nhEsc(e.id);
            var btns = e.status === 'pending' ? `<button class="btn" type="button" data-ack="${id}">${nhEsc(t.ack)}</button><button class="btn" type="button" data-snooze="${id}">${nhEsc(t.later)}</button>` : '';
            var mark = e.unread === undefined ? `<span class="dot">${nhIcon(tn)}</span>` : `<span class="dot${e.unread ? ' unread' : ''}">${nhIcon(tn)}</span>`;
            var src = e.image ? this._signedSrc(e.image) : '';
            var img = !e.image ? '' : src ? `<img class="thumb" src="${nhEsc(src)}" alt="" loading="lazy">` : '<span class="thumb"></span>';
            return `<div class="row r-${tn}" data-key="${id}">${mark}${img}<span class="txt"><span class="nm">${nhEsc(name)}</span><span class="sub">${nhSource(look, this._night())}${nhEsc(sub)}</span></span>${who && !btns ? `<span class="chip">${nhEsc(who)}</span>` : ''}${btns}</div>`;
          })
          .join('')
      : `<div class="empty">${nhEsc(t.nothing)}</div>`;
  }

  _render() {
    if (!this._config || !this._hass) return;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: 'open' });
      this.shadowRoot.addEventListener('click', (ev) => this._click(ev));
      // Built once: later updates patch the nodes inside <ha-card> (nhMorph), the card and its styles are kept.
      this.shadowRoot.innerHTML = `<style>${NotifyHubCard.styles()}</style><ha-card></ha-card>`;
    }
    var t = this._t();
    var id = this._config.entity || nhFind(this._hass);
    var st = id ? this._hass.states[id] : undefined;
    var a = st?.attributes;
    var body;
    var tone = 'ok';
    var subtitle = '';
    var pill = '';
    var limit = Math.max(1, Number(this._config.rows) || 4);
    if (!a?.notify_hub) {
      tone = 'idle';
      body = `<div class="empty">${nhEsc(t.not_found)}</div>`;
    } else if (this._config.mine) {
      // The user's own inbox: who they are in the subtitle, the unread count in the pill.
      var m = this._mine;
      var inbox = m?.inbox || { items: [], unread: 0 };
      var pendingMine = Number(a.counts?.pending) || 0;
      tone = pendingMine ? 'bad' : inbox.unread ? 'ok' : 'idle';
      subtitle = m?.person?.name || '';
      pill = inbox.unread ? nhFill(t.unread_n, { n: inbox.unread }) : t.all_read;
      var items = inbox.items.slice(0, limit).map((e) => Object.assign({}, e, { people: [] }));
      body = !m ? `<div class="empty">…</div>` : !m.person ? `<div class="empty">${nhEsc(t.no_person)}</div>` : `<div class="list">${this._rows(t, items, {})}</div>`;
    } else {
      var counts = a.counts || {};
      var pending = Number(counts.pending) || 0;
      tone = pending ? 'bad' : a.quiet ? 'idle' : 'ok';
      subtitle = a.quiet && a.quiet_hours ? nhFill(t.quiet_until, { t: a.quiet_hours[1] }) : counts.grouped && a.next_digest ? nhFill(t.next_digest, { t: a.next_digest }) : nhFill(t.sent, {}) + ` · ${counts.sent_today || 0}`;
      pill = pending ? nhFill(t.critical_n, { n: pending }) : t.all_quiet;
      var tiles = [
        // Every tile has its state badge: the tone of its count, grey (idle) at zero.
        ['sent', counts.sent_today, counts.sent_today ? 'ok' : 'idle'],
        ['grouped', counts.grouped, counts.grouped ? 'warn' : 'idle'],
        ['held', counts.held, 'idle'],
        ['pending', pending, pending ? 'bad' : 'idle'],
      ]
        .map(([k, v, cls]) => `<div class="tile${cls ? ` t-${cls}` : ''}" data-key="${k}"><span class="n">${nhEsc(v ?? 0)}</span><span class="k">${nhEsc(t[k])}</span>${cls ? '<span class="badge"></span>' : ''}</div>`)
        .join('');
      var list = this._rows(t, (a.recent || []).slice(0, limit), a.sources || {});
      body = `<div class="tiles">${tiles}</div><div class="list">${list}</div>`;
    }
    var title = this._config.title || t.title;
    var card = this.shadowRoot.querySelector('ha-card');
    card.className = `tone-${tone}${this._night() ? ' night' : ''}`;
    nhMorph(
      card,
      `<div class="banner">
          <div class="scene-box">${NotifyHubCard.scene(this._night(), tone)}</div>
          <div class="ground">${nhsFloor(this._night(), ...NHS_JOURNAL_FLOOR)}</div>
          <div class="head">
            <span class="ico">${nhIcon('bell')}</span>
            <span class="htxt"><span class="trow"><span class="title">${nhEsc(title)}</span>${pill ? `<span class="pill">${nhEsc(pill)}</span>` : ''}</span>${subtitle ? `<span class="subtitle">${nhEsc(subtitle)}</span>` : ''}</span>
          </div>
          ${nhOpenPanel(this._hass, this._config, t)}
        </div>
        <div class="body">${body}</div>`,
    );
  }

  // The header's scene: the panel's Journal one (letters flying down the street into the mailbox), the mailbox at the
  // right. On an alert to acknowledge its flag goes up and a beacon lights beside it.
  static scene(night, tone) {
    var k = nhsKit('card', night, tone);
    nhsJournal(k, [625, 79, 0.8]);
    return nhsSvg(k, 584);
  }

  async _click(ev) {
    var btn = ev.composedPath().find((n) => n?.dataset?.ack || n?.dataset?.snooze);
    if (!btn) return;
    btn.disabled = true;
    try {
      if (btn.dataset.ack) await this._hass.callService('notify_hub', 'acknowledge', { id: btn.dataset.ack });
      else await this._hass.callService('notify_hub', 'snooze', { id: btn.dataset.snooze });
    } catch (_err) {
      btn.disabled = false;
    }
  }

  static styles() {
    return `
      :host { --nh-ok: var(--success-color, #43a047); --nh-warn: var(--warning-color, #ffa600); --nh-bad: var(--error-color, #db4437);
              --nh-idle: var(--secondary-text-color, #727272); --nh-info: #2563eb; --nh-accent: #2563eb; }
      ha-card { overflow: hidden; container-type: inline-size; }
      ha-card.tone-ok { --c: var(--nh-accent); } ha-card.tone-bad { --c: var(--nh-bad); } ha-card.tone-idle { --c: var(--nh-idle); }
      .banner { position: relative; height: 90px; overflow: hidden; background: #eaf2fd; }
      .night .banner { background: #16233c; }
${NHS_CSS}
      /* The scene fades behind the title; a narrow card fades it further, a wide one shows the house too. */
      .scene-box { position: absolute; inset: 0; --fade: linear-gradient(90deg, rgba(0,0,0,.12) 44%, #000 64%); -webkit-mask-image: var(--fade); mask-image: var(--fade); }
      .scene { left: calc(100% - 652px); }
      .htxt { max-width: 48%; }
      @container (max-width: 380px) { .scene-box { --fade: linear-gradient(90deg, rgba(0,0,0,.12) 58%, #000 84%); } .htxt { max-width: none; } }
      @container (min-width: 640px) { .scene { left: calc(100% - 860px); } }
      .head { position: absolute; left: 16px; right: 16px; top: 16px; display: flex; align-items: flex-start; gap: 12px; }
      .open-panel { position: absolute; z-index: 2; top: 5px; right: 5px; width: 24px; height: 24px; border-radius: 50%; display: grid; place-items: center;
                    color: #33506b; background: rgba(255,255,255,.55); box-shadow: inset 0 0 0 1px rgba(255,255,255,.7);
                    -webkit-backdrop-filter: blur(4px); backdrop-filter: blur(4px); }
      .open-panel:hover { background: rgba(255,255,255,.75); }
      .open-panel:focus-visible { outline: 2px solid var(--nh-accent); outline-offset: 1px; }
      .open-panel svg { width: 16px; height: 16px; fill: currentColor; }
      .night .open-panel { color: #fff; background: rgba(255,255,255,.12); box-shadow: inset 0 0 0 1px rgba(255,255,255,.2); }
      .night .open-panel:hover { background: rgba(255,255,255,.22); }
      @container (max-width: 380px) { .banner:has(> .open-panel) .head { right: 36px; } }
      .ico { flex: none; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center;
             background: color-mix(in srgb, var(--c) 18%, #fff); color: var(--c); }
      .night .ico { background: color-mix(in srgb, var(--c) 30%, #1c2a48); }
      .ico .ic { width: 22px; height: 22px; fill: currentColor; }
      .htxt { flex: 1; min-width: 0; display: flex; flex-direction: column; }
      .title { font-size: 16px; font-weight: 700; color: #1f2937; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
      .subtitle { font-size: 13px; color: #4b5563; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
      .night .title { color: #f3f4f6; } .night .subtitle { color: #cbd5e1; }
      .trow { display: flex; align-items: center; gap: 8px; min-width: 0; }
      .pill { flex: none; font-size: 12px; line-height: 14px; font-weight: 600; padding: 3px 10px; border-radius: 999px;
              color: color-mix(in srgb, var(--c) 70%, #111); background: color-mix(in srgb, var(--c) 16%, #fff); }
      .night .pill { color: color-mix(in srgb, var(--c) 45%, #fff); background: color-mix(in srgb, var(--c) 25%, #1c2a48); }
      .body { container-type: inline-size; padding: 12px 16px 16px; display: flex; flex-direction: column; gap: 10px; }
      .tiles { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; }
      .tile { position: relative; display: flex; flex-direction: column; gap: 2px; min-width: 0; padding: 10px; border-radius: 10px;
              background: var(--secondary-background-color, rgba(127,127,127,.08)); }
      .tile .n { font-size: 20px; font-weight: 700; color: var(--primary-text-color); font-variant-numeric: tabular-nums; }
      .tile .k { font-size: 12px; line-height: 1.2; color: var(--secondary-text-color); }
      .tile.t-bad .n { color: var(--nh-bad); }
      .badge { position: absolute; right: 9px; top: 9px; width: 8px; height: 8px; border-radius: 50%; }
      .t-ok .badge { background: var(--nh-ok); } .t-bad .badge { background: var(--nh-bad); } .t-warn .badge { background: var(--nh-warn); } .t-idle .badge { background: var(--nh-idle); }
      .list { display: flex; flex-direction: column; gap: 6px; }
      .row { --c: var(--nh-ok); display: flex; align-items: center; gap: 10px; min-width: 0; padding: 8px 10px; border-radius: 10px;
             background: var(--secondary-background-color, rgba(127,127,127,.08)); }
      .row.r-bad { --c: var(--nh-bad); background: color-mix(in srgb, var(--nh-bad) 9%, var(--secondary-background-color, transparent)); }
      .row.r-warn { --c: var(--nh-warn); } .row.r-idle { --c: var(--nh-idle); } .row.r-info { --c: var(--nh-info); }
      .dot { flex: none; width: 30px; height: 30px; border-radius: 50%; display: grid; place-items: center;
             background: color-mix(in srgb, var(--c) 16%, transparent); color: var(--c); }
      .dot .ic { width: 16px; height: 16px; fill: currentColor; }
      .txt { flex: 1; min-width: 0; display: flex; flex-direction: column; }
      .nm { font-size: 14px; font-weight: 600; color: var(--primary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
      .sub { font-size: 12px; font-variant-numeric: tabular-nums; color: color-mix(in srgb, var(--c) 70%, var(--primary-text-color)); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
      .src { --sc: var(--secondary-text-color); display: inline-flex; align-items: center; gap: 4px; margin-right: 3px; vertical-align: top; color: var(--secondary-text-color); --mdc-icon-size: 14px; }
      .src.tinted { color: color-mix(in srgb, var(--sc) 75%, var(--primary-text-color)); }
      .src img { width: 14px; height: 14px; object-fit: contain; } .src ha-icon { color: var(--sc); display: inline-flex; }
      .src > span::after { content: ' ·'; }
      .chip { flex: none; max-width: 30%; font-size: 11px; font-weight: 600; padding: 2px 8px; border-radius: 999px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
              color: var(--secondary-text-color); background: color-mix(in srgb, var(--secondary-text-color) 14%, transparent); }
      /* No filled button (ha-* charter): an outline on a see-through face. */
      .btn { flex: none; font: inherit; font-size: 13px; font-weight: 500; cursor: pointer; padding: 4.5px 12px; border-radius: 18px;
             color: var(--primary-text-color); background: transparent; border: 1px solid color-mix(in srgb, var(--primary-text-color, #212121) 18%, transparent); }
      .btn:not([disabled]):hover { background: color-mix(in srgb, var(--nh-accent) 8%, transparent); border-color: color-mix(in srgb, var(--nh-accent) 40%, transparent); }
      .btn:focus-visible { outline: 2px solid var(--nh-accent); outline-offset: 2px; }
      .btn[disabled] { opacity: .5; cursor: default; }
      .empty { padding: 10px 2px; font-size: 13px; color: var(--secondary-text-color); }
      .row .btn + .btn { margin-left: -4px; }
      .thumb { flex: none; width: 40px; height: 30px; border-radius: 6px; object-fit: cover; background: var(--secondary-background-color, rgba(127,127,127,.1)); }
      .dot.unread { position: relative; } .dot.unread::after { content: ''; position: absolute; right: -1px; top: -1px; width: 9px; height: 9px; border-radius: 50%; background: var(--nh-accent); box-shadow: 0 0 0 2px var(--card-background-color, #fff); }
      @container (max-width: 308px) { .tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    `;
  }
}

export class NotifyHubCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
    this._render();
  }

  set hass(hass) {
    var first = !this._hass;
    this._hass = hass;
    // The form only needs hass for its pickers: handed over without rebuilding the schema at every state change.
    if (first) this._render();
    else if (this._form) this._form.hass = hass;
  }

  _render() {
    if (!this._hass || !this._config) return;
    var lang = nhLang(this._hass, this._config);
    var t = Object.assign({}, NH_CARD_I18N.en, NH_CARD_I18N[lang]);
    this._tr = t;
    if (!this._form) {
      this._form = document.createElement('ha-form');
      this._form.computeLabel = (s) => this._tr[`ed_${s.name}`] || s.name;
      this._form.addEventListener('value-changed', (ev) => {
        var value = Object.assign({}, ev.detail.value);
        for (var key of Object.keys(value)) if (value[key] === '' || value[key] == null || value[key] === NH_DEFAULTS[key]) delete value[key];
        this._config = Object.assign({ type: this._config.type }, value);
        this.dispatchEvent(new CustomEvent('config-changed', { detail: { config: this._config }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.data = Object.assign({}, NH_DEFAULTS, this._config);
    this._form.schema = [
      { name: 'entity', selector: { entity: { domain: 'sensor', integration: 'notify_hub' } } },
      { name: 'title', selector: { text: {} } },
      { name: 'mine', selector: { boolean: {} } },
      { name: 'rows', selector: { number: { min: 1, max: 8, mode: 'box' } } },
      {
        name: 'illustration_theme',
        selector: { select: { mode: 'dropdown', options: ['auto', 'day', 'night'].map((v) => ({ value: v, label: t[`it_${v}`] })) } },
      },
      { name: 'animations', selector: { boolean: {} } },
      {
        name: 'language',
        selector: { select: { mode: 'dropdown', options: Object.keys(NH_CARD_I18N).map((l) => ({ value: l, label: l })) } },
      },
    ];
  }
}

if (!customElements.get('notify-hub-card')) pickerDefine('notify-hub-card', NotifyHubCard);
if (!customElements.get('notify-hub-card-editor')) pickerDefine('notify-hub-card-editor', NotifyHubCardEditor);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === 'notify-hub-card')) {
  var nhT = Object.assign({}, NH_CARD_I18N.en, NH_CARD_I18N[nhLang(document.querySelector('home-assistant')?.hass, {})]);
  window.customCards.push({ type: 'notify-hub-card', name: nhT.card_name, description: nhT.card_desc, preview: true });
}
