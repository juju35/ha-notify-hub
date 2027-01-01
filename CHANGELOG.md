# Changelog

## 1.10.0 - 2027-01-01

### Features
- **`animations: false`**: stops everything that moves in one card, its animations and its transitions, and keeps its states and its buttons. In YAML and in the visual editor, for the card. Nothing changes without it, and the reduced motion setting of the system still stops them everywhere.

### Fixes
- **Integration icon**: it comes in the two sizes Home Assistant expects, 256 px and 512 px for the high-density screens.

## 1.9.2 - 2026-12-30

### Performance
- The JavaScript files of the release are minified: they are about a quarter smaller, so dashboards download and read them faster.
- **Lighter panel**: it loads only the language shown, instead of carrying the 22 of them: about half less to download. On a slow connection, its first opening may show English for an instant.

## 1.9.1 - 2026-12-29

### Performance
- The panel opens faster the first time after an update, away from home above all: Home Assistant now sends the files of the integration compressed, 120 KB instead of 400 KB
- **Journal**: a notification that comes in no longer draws the whole list again: the rows already there keep their pictures, and the focus of the keyboard is kept

## 1.9.0 - 2026-12-27

### Features
- **Named escalation policies**: `escalation_policies` (Configure → Extras, as YAML) defines escalations by name, each with its own steps, and `policy` in `notify_hub.send` (or in the `data` of `notify.notify_hub`) picks one for a critical notification — a server problem wakes one person, a water leak everyone. Without `policy`, nothing changes; an unknown name uses the default escalation and leaves a warning in the log (#61).
- The panel shows a line per policy (Routing tab), and in the journal the policy a notification follows with its next step.
- On a phone, the journal's buttons go under the text, which gets the whole width.

### Fixes
- A critical notification acknowledged, snoozed or resolved while the hub is still sending it (the first alert included) or another one stays so: it no longer comes back on the phones as *To acknowledge*, nor escalates.
- The Routing tab, the README and the user guide give the right delay of the SMS: it counts from the first alert, so 5 min after the second one by default, not 10.

## 1.8.0 - 2026-12-25

### Features
- **Card**: a round button at the top right of the header opens the panel: the Journal, or My notifications with `mine: true` and for the users who are not administrators.

## 1.7.1 - 2026-12-24

### Fixes
- The diagnostics name nobody: the people, phones, calendars and sources are numbered or hidden.

## 1.7.0 - 2026-12-22

### Features
- **A header per tab** in the panel, by day and by night: the street and its mailbox (Journal), a sorting office (Routing), a checkpoint with the light of the priorities and the clock of the quiet hours (Rules), the house cut open (Sources), a pile of letters per day and the ring of the priorities, from your own last seven days (Statistics), a reading corner (My notifications) and a workshop (Settings).
- Each scene shows the hub's state: a beacon lights on a critical notification to acknowledge, "z z z" in the quiet hours. In Rules, the light turns red and the barrier opens.
- On a phone, the main item of the scene stays in sight between the title and the buttons, instead of a faded mailbox.
- The card's header takes the Journal scene: the mailbox in its street, its flag up and a beacon beside it on an alert.

## 1.6.1 - 2026-12-22

### Fixes
- **A phone without cloud push** (the Companion app without Google services) that is not connected to Home Assistant no longer loses its notifications: they wait as *Phone offline* in the journal and are sent within 30 seconds of its connection, for 24 hours at most, outside the quiet hours unless critical. A critical one escalates meanwhile, to the SMS service too, instead of ending as *Failed*. The log says it once in one line, without a traceback. The same whether the person's channel is the phone's `notify.mobile_app_*` service or its notify entity (#49).

## 1.6.0 - 2026-12-22

### Features
- Add **Header on phones** to Settings: Tall gives phones a 118 px header, with the scene under the title and the buttons.
- Draw the header, the tabs and the folded bar up to the edges of the screen on phones with a status bar, a camera or a status capsule, their content staying clear of it.

## 1.5.0 - 2026-12-22

### Features
- Add detail to the mailbox in the illustrated header.

## 1.4.0 - 2026-12-21

### Features
- **Take a notification back by its tag**: `notify.notify_hub` called with `message: clear_notification` and a `data.tag` (the Companion app's way) resolves the open notifications with that tag instead of sending one — off the phones, no more escalation. `notify_hub.resolve` also takes a `tag`. An integration whose alert is over (a lock locked again) now stops the hub's reminders.

## 1.3.0 - 2026-12-19

### Features
- **Conditions on a source's rule**: Home Assistant conditions (state, time, zone, template, and/or/not…), written as in an automation, decide when its routing applies — forced priority, people, duplicate delay, quiet hours ignored, muted. While they are false, only its look (name, icon, color, link, channel) applies and the notification follows the hub's own rules. Templates get the notification (`notification.title`, `.message`, `.priority`, `.source`, `.topic`). Checked when saved, also for the delay of the captured notifications of a source forced to critical; edited as YAML in the panel's **Sources** tab or in **Configure → Sources**.
- **A link and an Android channel per source**: `url` opens a dashboard, a page, an app or an entity (`entityId:…`) when one of its notifications is tapped (a `url` given to send wins); `channel` puts its notifications in their own Android notification channel, whose sound and importance are set on the phone (critical ones keep the alarm channel).
- **Announcement volume**: `tts_volume` sets the media players to a volume for an announcement and `tts_restore` (on by default) puts each one back to its own volume once the sentence is over. A player that can announce gets the sentence as an announcement, so it pauses what it plays and resumes it (`tts.speak` if that fails); the announcements of one player follow one another, so a second one never takes the first one's volume for the player's own. In the panel's **Routing** tab and **Configure → Extras**.
- **Migration assistant** (Settings tab): finds the automations and scripts that send to a phone directly (`notify.mobile_app_…`, at any depth) and rewrites the steps ticked to `notify.notify_hub`, for the person the phone belongs to, with `priority: high` turned into an alert and a critical sound into the critical priority (the other `push` keys kept). A copy of each file is kept, then the automations or the scripts are reloaded; the steps the hub would change (`notify.notify`, another channel, a phone nobody owns, buttons that fire an event, templates) are listed and left alone, and a file that cannot be read is named.
- **View as** in *My notifications*: an administrator opens another person's choices and inbox, and changes them for that person (the tab's count stays their own).

### Fixes
- A critical notification keeps the other `push` keys given to send (a badge, a category) along with the critical sound, which they used to replace.

## 1.2.1 - 2026-12-18

### Fixes
- Document **Only when named** and per-recipient digests in the user guide and place the option under **Per person** in the README.

## 1.2.0 - 2026-12-17

### Features
- Opt into named-only delivery per person. Digests respect each message’s requested recipients (#41).

## 1.1.0 - 2026-12-13

### Features
- New icon, in the shared style of the ha-* integrations: a rounded tile in the colour of its family, a white pictogram that says what it does and a round badge for the detail (mdi:bell-ring + mdi:inbox-full). The sidebar entry now shows `mdi:bell-ring` (was `mdi:bell-badge-outline`), the same pictogram as the icon.

## 1.0.3 - 2026-12-12

### Fixes
- **The cards no longer stay in English on the first opening of the app**: only English ships in the bundle, every other language is fetched when a card first needs it, and the cards are redrawn once it is in. That redraw only reached the cards attached to the page, while Home Assistant builds a view's cards and gives them their state before attaching them (one by one in the masonry view, and a cached view keeps them detached): a card drawn in English meanwhile kept English until the page was reloaded, whatever its `language` option. Every card and visual editor configured so far is now redrawn, attached or not; the language picked in Home Assistant's profile is fetched at start-up even when the page does not show it yet; and a language file that fails to load (a cold start, a network hiccup) is fetched again a few times, with a growing delay, instead of leaving English for good.
- **Buttons per the ha-* charter** (card and panel): an outline in the text color on a see-through face, 18 px radius, 13 px text; the main action (a notification's own button) with an accent outline, Acknowledge all and the critical test with a red one. The panel's filters are outlined and the picked one gets an accent outline instead of a blue fill; the folded bar's picked tab and active button lose their tinted fill. The card's and the panel's notification rows take the 10 px radius.

## 1.0.2 - 2026-12-09

### Fixes
- The page background a theme sets behind every page (`ha-panel-background`, e.g. the ha-christmas scenery) now really shows behind the panel: Home Assistant paints the custom panel's wrapper with the page color, which hid it; the panel makes that wrapper transparent.

## 1.0.1 - 2026-12-09

### Fixes
- The panel page is transparent, so the background a theme sets behind every page (`ha-panel-background`, Home Assistant 2026.12+, e.g. the ha-christmas scenery) shows behind the panel instead of being hidden by a flat color. Unchanged with themes that set no such background.

## 1.0.0 - 2026-12-06

First stable version: same features as 0.13.0, the options and the actions stay compatible.

### Fixes
- Camera snapshots no journal entry points to any more (a notification lost before it was saved, a send that failed after its snapshot) are deleted at startup and every 6 hours, once older than an hour; removing the integration deletes its snapshots folder.

## 0.13.0 - 2026-12-05

### Features
- **Remind me later**: a *Later* button on the critical notifications and the alerts (phones; card and journal for a critical one waiting) clears the notification and sends it again after `snooze_minutes` (30 by default) to the same people — held until the end of the quiet hours if it falls in them; a critical one starts its escalation again. `snooze_alerts` turns it off on the alerts. New `notify_hub.snooze` action.
- **Buttons of your own** (`actions` of `notify_hub.send`, up to 3): an action to run (`script.open_gate`, with its `data`) or a `uri` to open. Pressed on a phone or in the panel, the action runs, the answer is kept in the journal and the notification is cleared everywhere (a critical one acknowledged). Buttons that run an action are refused from a user who is not an administrator.
- **Image or camera snapshot** (`image`, `camera`): shown in the notification, the journal and the card; snapshots kept in `.storage/notify_hub_images/` and served to signed-in users only (`/api/notify_hub/image/<id>.jpg`), deleted with their journal entry.
- **`tag`**: a new notification with the same tag replaces the previous one, on the phones and in the journal (it was already the phones' tag when given in `data`).
- **`resolve_when`** (`{entity_id, state}`): once true, the notification is resolved — cleared from the phones, no more escalation, out of the digest; not sent when it already is. New `notify_hub.resolve` action.
- **Bursts**: past `burst_count` (10) notifications of one source within `burst_minutes` (5), the next ones of that window are sent as one summary when it ends (0: off; never a critical one).
- **Voice announcements**: the priorities chosen (`tts_priorities`, critical by default; `speak` per notification) said on the speakers of the rooms where someone is (`speakers`: media players through `tts_engine`, Assist satellites); never in the quiet hours unless critical, nor for a notification sent to some people only (unless `speak: true`).
- **Per person**: their own quiet hours or a *do not disturb* entity hold their alerts and infos until it ends; their language (set in the panel, else their profile's) for the buttons, the digest and the `translations` given to send.
- **Escalation in steps** (`escalation_steps`; a step with channels only, an SMS, notifies nobody else) with an on-call calendar (`on_call_calendar`), in a new *Extras* step of the options.
- **Statistics** tab: notifications per day and priority, per source with their share, acknowledgement rate and time, and a *Send to the digest* button on the noisy sources (3 alerts and infos a day or more).
- **Inbox**: *My notifications* lists what the person received, unread ones marked and counted on the tab, with *Mark all read*; the card shows it with `mine: true`.
- **Automations**: `notify_hub_acknowledged`, `_snoozed`, `_resolved`, `_escalated` and `_action` events, also device triggers of the Notify Hub device; the away mode as a switch (`switch.notify_hub_away_mode`).
- The journal keeps up to 2000 notifications (was 500), for the 30-day statistics.

## 0.12.1 - 2026-11-29

### Fixes
- Contrast: the panel's cards stand out from the page with a deeper soft shadow (raised cards with a thin edge in a dark theme) and their rows from the cards, as in the other ha-* panels.

## 0.12.0 - 2026-11-28

### Features

- **My notifications**: a new panel tab where every user, administrator or not, picks the priorities (alert, info, digest) and the sources the person linked to their account receives; critical notifications always come through. The panel is now open to every user — a non-administrator only gets this tab, the other tabs and their commands stay reserved to administrators.
- When everyone at home turned a notification off, it goes on as when nobody is home (the people away who want it, or the digest); a notification nobody wants is kept in the journal as *unsubscribed*; each person's digest only lists what they still want. The Routing tab shows what each person turned off.

## 0.11.0 - 2026-11-27

### Features
- Illustrated header (card and panel): a mailbox on its post with letters flying in along a dotted path. On an alert to acknowledge, its flag goes up and a bell rings beside it.
- Card: the status pill sits right after the title, like on the other ha-* cards; a long subtitle ends before the scene.

## 0.10.1 - 2026-11-27

### Fixes
- Tiles have the 10 px corner radius shared by the ha-* cards.
- Illustrated header (card and panel): the ground bar is 10 px thick and the warning colour is the theme's `--warning-color` (fallback `#ffa600`), like on the other ha-* cards.

## 0.10.0 - 2026-11-26

### Features
- **Captured notifications held back** (#22), in the Sources step of the options, off by default: a **grace period after startup** (`capture_grace_minutes`: what is captured during these minutes after Home Assistant started waits until the end of it), a **delay before sending** (`capture_delay_minutes`) and **capture rules** (`capture_rules`, YAML) by kind (repair / persistent), integration and id with wildcards (`restart_required_*`): `action` send, ignore, journal (kept in the journal only) or digest, a `delay_minutes` of their own, and a shared `topic` that makes notifications of several sources about the same incident duplicates of the first. A held notification is sent only if it is still there when its wait ends (a repair fixed, a notification dismissed meanwhile is dropped); a source forced to the critical priority is never held back.

## 0.9.0 - 2026-11-24

### Features
- **People left out** (#18): in the Routing tab, *Do not notify this person* (under *Channels*) keeps a person out of every notification, named ones included — technical accounts (an MCP or MQTT user), a wall tablet. They are listed last, folded to their name (*Not notified*), and no longer offered in a source's people. Option `excluded_people`.
- **Presence from a sensor** (#18): a person's presence can be read from a binary sensor (a room presence system such as ESPresence), an input boolean or a device tracker instead of their location: `on` or `home` is at home; while it is unavailable, the person's location counts. Picked under *Channels* (presence, occupancy and motion sensors first), shown next to *Home* / *Away*. Option `presence`.

## 0.8.0 - 2026-11-24

### Features
- Notify entities as channels (#14): the integrations on Home Assistant's notify entity platform (Telegram bot, …) are offered in the channel pickers (people, SMS escalation), named after the entity, and sent to with `notify.send_message` (message and title). `notify.send_message` itself, which needs an entity, is no longer offered as a channel; the hub's own entity never is.

## 0.7.3 - 2026-11-24

### Maintenance
- The frontend source is split into ES modules: `src/notify-hub-panel/` (entry `src/notify-hub-panel/index.js`), `src/notify-hub-card/` (entry `src/notify-hub-card/index.js`), cut at its sections, with the translations in one file per language (`i18n/<lang>.js`). `scripts/build-frontend.mjs` assembles them, in their original order, into `custom_components/notify_hub/frontend/notify-hub-panel.js`, `custom_components/notify_hub/frontend/notify-hub-card.js`, no longer committed; the tests, the screenshots and the release build them first. The release zip is unchanged.

## 0.7.2 - 2026-11-22

### Performance
- Card picker: the previews are back (`preview: true`), and light. Each card's preview is drawn only once it scrolls into view of Home Assistant's card picker, which otherwise builds the preview of every card at once: until then it holds Home Assistant's state (no render, no history request, no animation). On a dashboard or in the card editor the card is drawn as before.

## 0.7.1 - 2026-11-22

### Performance
- Card picker: the cards no longer ask Home Assistant for a live preview (`preview: false` in `window.customCards`). The picker drew every card at once (history requests, animations), which made the list slow to open; it now shows each card's description instead.

## 0.7.0 - 2026-11-21

### Features
- Panel: past 24 px of scroll the top bar folds into one sticky bar, as on the dashboards' illustrated headers (ha-dashboard-header) — the icon, title and line, the tabs as round icon pills with their counts, the status pill and the round buttons; back at the top it unfolds. The content does not move. On a narrow panel the pills get a row of their own under the bar, the status turns to a dot and only the first round button is kept.

## 0.6.0 - 2026-11-21

### Features

- A muted source still lets its critical notifications through (a leak, smoke…): they are sent and wait for their acknowledgement as usual; the rest stays muted
- Panel, Sources tab: the priorities (tags and the priority list of a source) are shown in the panel's language

### Fixes

- Captured persistent notifications: one raised by a channel of the hub itself (`notify.persistent_notification` set as a person's channel) was captured and sent again, for ever; the hub's own sends are no longer captured
- Panel, Sources tab on a phone: a source's tags go on their own line under its name instead of squeezing it (« Quiet hours ignored » was wrapped on three lines)

## 0.5.0 - 2026-11-21

### Features

- The hub as a notify target: a `notify.notify_hub` action (`message`, `title`, `target` for the people, `data` with the hub's `priority`, `topic`, `source`, `url`) and a `notify.notify_hub` entity for `notify.send_message` — pick it in any integration that asks for a notify service, and its notifications follow the hub's rules
- Sources: a notification sent by an integration (through `notify.notify_hub` or `notify_hub.send`) is filed under that integration, found from the call
- The hub never lists or calls itself as a channel (no loop)

## 0.4.0 - 2026-11-21

### Features

- Sources tab: set a source's people (and its other rules) ahead of its first notification — pick any loaded integration in the list
- Source cards name the people a source is reserved for; the Routing tab lists, under each person, the sources reserved for them

## 0.3.0 - 2026-11-21

### Features

- Sources: each notification is filed under its source — found by itself from the calling automation or script (the integration most of its entities belong to, helpers and templates left aside; the automation itself otherwise), or given to `notify_hub.send` as an integration domain, an entity id or a free text; the action returns it (`source`)
- Per-source rules (panel's new **Sources** tab, or YAML in the options flow): name, icon, color, forced priority, people, duplicate delay, quiet hours ignored, muted (kept in the journal as `muted`, sent to nobody)
- The source's icon and color go to the Android notifications (`notification_icon`, `color`); the journal and the card show the integration's logo (or the icon set), tinted with its color
- Journal: click a source to show only its notifications
- Capture (both off by default): Home Assistant's persistent notifications and new repairs go through the hub too, filed under their integration
- Options flow: a menu between the rules and the sources

## 0.2.0 - 2026-11-20

### Features

- Panel: the top bar can be hidden (Settings tab, `hide_header`), the tabs staying with the menu and the buttons, like the other ha-* panels
- Card: the header illustration (`illustration_theme`) is in the visual editor
- Card: the header scene sits in the bottom-right corner, under the status pill (70 px high), so the title and subtitle stay clear at every width
- Card and panel: every count tile carries its state badge (grey at zero)

### Fixes

- Card and panel no longer change height or make the dashboard scroll by themselves on state updates: the card patches its DOM in place (it was rebuilt, collapsing for a moment, at every change of the hub's sensor), and neither reacts to entities it does not use
- Panel: a field being edited in Rules or Settings keeps its focus and its value when the data refreshes (every 30 s or at each notification)
- Card: the counts switch to two columns on narrow cards (the container query never applied; "To acknowledge" overflowed at 300 px)
- Card and panel: the status pill sits on the title's line; on a narrow panel it shows the count alone instead of hiding the title
- Card: the notification ages ("3 min") move on by themselves
- Panel: "nobody" and "failed" statuses translated; tabs reachable with the arrow keys; the toast is announced to screen readers
- A phone renamed in Home Assistant still gets its notifications (the Companion app service is named after the registered device name)
- A digest nobody can receive (no channel, or every channel failing) keeps its notifications queued for the next digest instead of dropping them as "nobody"
- The actions work on Home Assistant 2024.12 (the documented minimum): `async_loaded_entries` only came later

### Performance

- Card and panel: the hub's sensor is looked up once instead of scanning every state at each update
- The counts are computed once per change of the journal instead of once per sensor

### Maintenance

- Version consistency also checks `const.py` and the panel and card version constants
- Layout regression check (`scripts/layout_check.py`) run by the Screenshots workflow
- Tests for the WebSocket commands, the options flow, the diagnostics and the dashboard resources (coverage 76 % → 90 %)

## 0.1.1 - 2026-11-20

### Fixes

- Panel: illustrated header 90 px high, like the card and the other ha-* panels (was 110 px)

## 0.1.0 - 2026-11-20

### Features

- `notify_hub.send`: one action for every automation, with four priorities (critical, alert, info, digest), a topic, a source and the people concerned
- Each person's phones found from their `person` entity, overridable per person
- Quiet hours, duplicates dropped, digests at chosen times, away mode
- Critical notifications: Acknowledge button, escalation to everyone then to an SMS service, cleared on every phone once acknowledged
- `notify_hub.acknowledge` and `notify_hub.send_digest` actions, `notify_hub_notification` event
- Sensors: sent today, grouped, held, duplicates avoided, to acknowledge
- Sidebar panel (journal, routing, rules, settings) with a badge while something waits for an acknowledgement
- Lovelace card with an animated illustrated header and the Acknowledge button
- 22 languages
