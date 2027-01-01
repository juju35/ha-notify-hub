# ha-notify-hub

<!-- ha-marketplace:exclude-start -->
[![Marketplace](https://img.shields.io/badge/Marketplace-Custom-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![HACS Validation](https://github.com/juju35/ha-notify-hub/actions/workflows/hacs.yml/badge.svg)](https://github.com/juju35/ha-notify-hub/actions/workflows/hacs.yml)
[![Validate](https://github.com/juju35/ha-notify-hub/actions/workflows/validate.yml/badge.svg)](https://github.com/juju35/ha-notify-hub/actions/workflows/validate.yml)
[![Lint](https://github.com/juju35/ha-notify-hub/actions/workflows/lint.yml/badge.svg)](https://github.com/juju35/ha-notify-hub/actions/workflows/lint.yml)
[![Release](https://img.shields.io/github/v/release/juju35/ha-notify-hub)](https://github.com/juju35/ha-notify-hub/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/juju35/ha-notify-hub/blob/main/LICENSE)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/julienstep9)
<!-- ha-marketplace:exclude-end -->

<p align="center">
  <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/custom_components/notify_hub/brand/icon.png" alt="Notify Hub" width="120">
</p>

<p align="center">💛 <b>Free and open source.</b> Support my work with a coffee or a <a href="https://github.com/juju35/ha-notify-hub">star on GitHub ⭐</a><br>
<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="36"></a></p>

<p align="center"><a href="https://juju35.github.io/homeassistant-projects/projects/ha-notify-hub/manual/"><img src="https://img.shields.io/badge/%F0%9F%93%96%20User%20manual-start%20here-2E7D32?style=for-the-badge" alt="User manual — start here" height="36"></a></p>

<p align="center"><b>New to Notify Hub?</b> The <a href="https://juju35.github.io/homeassistant-projects/projects/ha-notify-hub/manual/">user manual</a> walks you through it: <a href="https://juju35.github.io/homeassistant-projects/projects/ha-notify-hub/manual/getting-started/">getting started</a> · <a href="https://juju35.github.io/homeassistant-projects/projects/ha-notify-hub/manual/priorities/">priorities</a> · <a href="https://juju35.github.io/homeassistant-projects/projects/ha-notify-hub/manual/sending/">sending</a> · <a href="https://juju35.github.io/homeassistant-projects/projects/ha-notify-hub/manual/sources/">sources</a> · <a href="https://juju35.github.io/homeassistant-projects/projects/ha-notify-hub/manual/troubleshooting/">troubleshooting</a></p>

Home Assistant integration that puts **one hub in front of all your notifications**: your automations call `notify_hub.send` with a priority, and the hub decides who gets it, on which phone, and when — quiet hours, duplicates dropped, low-priority messages grouped in a digest, critical ones escalated until someone acknowledges them. A sidebar **panel** shows the journal and sets the rules; a Lovelace **card** shows what happened today.

[![Open your Home Assistant instance and open a repository inside the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-notify-hub&category=integration)

| Card | Waiting for an acknowledgement |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/card.png" alt="Notify Hub card" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/card-ringing.gif" alt="Notify Hub card with a critical notification" width="400"> |

<img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/panel-journal.png" alt="Notify Hub panel, journal" width="800">

## Features

- **One action for every automation** — `notify_hub.send` with a message, a priority and optionally a topic, a source and the people concerned; no more list of `notify.mobile_app_*` to keep up to date
- **A notify target for every integration** — `notify.notify_hub` (action and entity) can be picked wherever an integration asks for a notify service
- **People, not phones** — each person's phones are found from their `person` entity (Companion app device trackers); override them per person in the panel; leave out the accounts that are not recipients (technical accounts, a wall tablet), and read a person's presence from a binary sensor (room presence such as ESPresence), an input boolean or a device tracker instead of their location
- **Any notify channel** — besides the legacy `notify.*` actions, the **notify entities** (Telegram bot, …) can be picked as a person's channel or the SMS escalation; the hub sends to them with `notify.send_message` (message and title)
- **Four priorities**
  - `critical`: sent at once to everyone concerned, through quiet hours, with the critical sound (iOS) and an **Acknowledge** button
  - `alert`: to the people at home (everyone when nobody is), held during quiet hours
  - `info`: to the people at home, held during quiet hours; with nobody home, kept for the digest — or sent to everyone with the **away mode** on
  - `digest`: always grouped and sent at the digest times
- **Quiet hours** — alert and info notifications are held and delivered when they end
- **Duplicates dropped** — the same topic (or the same title and message) within N minutes is sent once
- **Digests** — one grouped notification at the times you choose (08:00 and 19:00 by default)
- **Escalation** of critical notifications — not acknowledged after 5 min: sent again to everyone; 5 min later (10 min after the first alert): to an SMS service of your choice
- **Sources** — each notification is filed under its integration, found by itself from the automation that sends it (or given as an integration, an entity or a text); per source: name, icon, color, a link opened when its notifications are tapped, an Android notification channel, forced priority, people, duplicate delay, quiet hours ignored, or muted (its critical notifications still go through) — and **conditions** (any Home Assistant conditions: state, time, zone, template, and/or/not) deciding when that routing applies
- **Captured notifications** (optional) — Home Assistant's persistent notifications and new repairs go through the hub too, filed under their integration
- **Acknowledge** from the phone notification, the card or the panel: the notification is cleared on every phone
- **Remind me later** — a *Later* button on the phones for the critical notifications and the alerts (and on the card and the panel's journal for a critical one waiting): cleared now, sent again after 30 minutes to the same people — held if that falls in the quiet hours
- **Buttons of your own** — up to 3 buttons per notification (`actions`): run a script or an action (open the gate) or open a link; pressed on a phone or in the panel, the answer is kept in the journal
- **Image or camera snapshot** — `image` (a URL) or `camera` (a snapshot taken when it is sent) shown in the notification, the journal and the card
- **Updated, not stacked** — a `tag`: a new notification with the same tag replaces the previous one (washing machine progress, a countdown)
- **Resolved by itself** — `resolve_when` (an entity and a state, *the garage door closed*): once true, the notification leaves the phones, stops escalating and leaves the digest; not sent at all when it already is
- **Bursts summed up** — past 10 notifications of one source within 5 minutes, the next ones of that window are sent as one summary (never a critical one)
- **Voice announcements** — critical notifications (or the priorities you choose) said on the speakers of the rooms where someone is (media players through a TTS engine, Assist satellites), at an announcement volume of your choice and back to each player's own volume afterwards; a player that can announce resumes what it played
- **Per person** — their own quiet hours or a *do not disturb* entity (a phone's focus sensor) hold their alerts and infos; their language for the buttons, the digest and the `translations` given to send (else their profile's)
- **Escalation in steps** — any number of steps (who, which channel, after how long), with an **on-call calendar** naming who to wake; **named policies** to pick the escalation of each critical notification
- **Statistics** — a panel tab with the notifications per day, per priority and per source, the acknowledgement rate and time, and the noisy sources to send to the digest in one click
- **Inbox** — each person's received notifications, unread ones marked, in *My notifications* and on the card (`mine: true`); an administrator opens anyone's *My notifications* (**View as**) to set it up for them
- **Migration assistant** — finds the automations and scripts that still send to a phone directly (`notify.mobile_app_…`) and rewrites the steps you tick to go through the hub, after a copy of the file
- **Automations** — events and device triggers when a notification is acknowledged, snoozed, resolved, escalated or one of its buttons pressed; the away mode as a switch
- **Panel** (administrators) — journal with filters (by status or source), people and channels, rules, sources, statistics, settings and test buttons; an illustrated header per tab; a red badge on the sidebar entry while something waits for an acknowledgement; the top bar can be hidden (Settings tab), the tabs staying with the menu and the buttons
- **Card** — today's figures and the latest notifications, with the Acknowledge and Later buttons, or the user's own inbox
- Animated illustrated header: letters flying down the street into the mailbox, its flag up and a beacon lit when something critical waits; light and dark
- **Sensors** — sent today, grouped, held, duplicates avoided, to acknowledge
- Journal kept across restarts (7 days by default)
- 22 languages

## Prerequisites

- Home Assistant 2024.12 or later
- The [Companion app](https://companion.home-assistant.io) on the phones, each linked to a `person`

<!-- ha-marketplace:exclude-start -->
## Installation

### Via the Marketplace (recommended)

Click the button below to add the repository directly:

[![Add to the Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-notify-hub&category=integration)

Then click **Install** and restart Home Assistant.

Or manually:

1. Open **Settings → Marketplace → Add from link** (top right; this needs a GitHub account connected)
2. Add `https://github.com/juju35/ha-notify-hub` — Type: **Integration**
3. Open **Notify Hub** and click **Install**
4. Restart Home Assistant

The card is **part of the integration**: at startup it is added to the dashboard resources (`/notify_hub_static/notify-hub-card.js`, module). After an install or an update, restart Home Assistant and refresh the browser (clear the companion app cache if needed).

If your dashboards are in YAML mode, the card is loaded on every page without going through the resources.

### Manual

Copy `custom_components/notify_hub/` to `/config/custom_components/notify_hub/`, then restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Configuration

### Integration

**Settings → Devices & services → Add integration → Notify Hub**. One instance; everything has a default, so there is nothing to fill in. The **Notify Hub** panel appears in the sidebar (administrators); the rules can also be changed from the integration's **Configure** button.

### Sending

```yaml
action: notify_hub.send
data:
  message: "Leak detected under the kitchen sink"
  title: "Water leak"
  priority: critical
  topic: leak_kitchen   # optional: what counts as the same notification for the duplicates
  source: Safety        # optional: an integration (hue), an entity or a text; found from the automation when left out
  people:               # optional: everyone when left out
    - person.alex
  url: /lovelace/home   # optional: opened when the notification is tapped
  data: {}              # optional: extra Companion app data, merged as is
```

The action returns the journal entry (`id`, `status`, `people`, `source`), so a script can wait for the acknowledgement.

#### The extras of `notify_hub.send`

```yaml
action: notify_hub.send
data:
  message: "Someone is at the gate"
  priority: alert
  camera: camera.gate              # a snapshot taken now, shown in the notification (or image: <url>)
  actions:                         # up to 3 buttons (the phones show three)
    - title: Open the gate
      action: script.open_gate     # any action, with its data
      data: {}
    - title: See the camera
      uri: /lovelace/cameras       # a link opened on the phone
  tag: gate                        # a new notification with this tag replaces this one
  resolve_when:                    # cleared once true (not sent at all when it already is)
    entity_id: binary_sensor.gate_open
    state: "off"                   # default off; a list of states works too
  speak: true                      # announce it on the speakers (default: by priority)
  translations:                    # each person gets their language (default: message and title above)
    fr: { title: "Portail", message: "Quelqu’un est au portail" }
```

- **Buttons**: a critical notification shows *Acknowledge* first, then your buttons, then *Later* while there is room (three in all). Pressed, the action runs with the user who pressed it, the notification is cleared everywhere (a critical one acknowledged) and the journal keeps the answer; a `notify_hub_action` event is fired.
- **Snapshots** are kept in `.storage/notify_hub_images/` — not under `www/` — and served at `/api/notify_hub/image/<id>.jpg` to signed-in users only (the Companion apps sign their requests themselves); they are deleted with their journal entry, the ones left behind (a notification lost before it was saved) at startup and every 6 hours, and the whole folder when the integration is removed. When the snapshot fails, the camera's live picture is used.
- **Who may add buttons that run an action**: automations, scripts and administrators; a call made by a user who is not an administrator is refused (links, `uri`, are allowed to anyone).
- **Escalation policy**: `policy: household` makes a critical notification follow that [named escalation](#escalation-policies) instead of the default one.
- **Voice**: a notification sent to some `people` only is not said aloud, unless `speak: true`.
- The extras are also read from `data` of `notify.notify_hub`.

### From other integrations: `notify.notify_hub`

Many integrations only ask for a **notify service** to send their alerts to. Pick **`notify.notify_hub`** there: their notifications then go through the hub's rules like any other, filed under the integration that sent them.

```yaml
action: notify.notify_hub
data:
  title: "Low battery"
  message: "Kitchen sensor at 5 %"
  target:               # optional: the people (everyone, by priority and presence, when left out)
    - person.alex
  data:                 # optional: the hub's keys, the rest goes to the phones as is
    priority: alert     # info when left out
    topic: battery_kitchen
    url: /lovelace/home
```

To take a notification back once its alert is over, call it with `message: clear_notification` and the notification's `tag` in `data` (as for the Companion app): nothing is sent, and the open notifications with that tag are resolved — off the phones, no more escalation. Any sender can resolve any tag, so give yours a prefix of its own (House Rules uses `house_rules_<rule>`).

There is also a `notify.notify_hub` **entity**, for the integrations and automations that use `notify.send_message` (message and title only, sent as an info). A source's rules (forced priority, people, muted…) are the simplest way to tune an integration that cannot pass a priority.

> An integration that both posts a persistent notification and calls a notify service would reach the hub twice with the captured notifications on: give it `notify.notify_hub` or rely on the capture, not both.

| Action | What it does |
|---|---|
| `notify_hub.send` | Sends a notification through the hub's rules |
| `notify_hub.acknowledge` | Acknowledges one critical notification (`id`), or every pending one when left out; returns the number acknowledged |
| `notify_hub.send_digest` | Sends the digest now; returns the number of notifications it grouped |
| `notify_hub.snooze` | Remind me later: clears a notification (`id`) and sends it again after `minutes` (default 30) |
| `notify_hub.resolve` | Resolves a notification (`id`), or every open one with that `tag`: cleared from the phones, no more escalation, out of the digest; with neither, every open one with a tag or a `resolve_when` |

Each notification also fires a `notify_hub_notification` event with its journal entry, and `notify_hub_acknowledged`, `notify_hub_snoozed`, `notify_hub_resolved`, `notify_hub_escalated` and `notify_hub_action` follow what happens to it (id, title, message, priority, source, and who did it). The same five are **device triggers** of the Notify Hub device, optionally for one source or priority.

### Reminders, bursts, voice and escalation in steps

Set in the panel (**Rules**: reminder delay and bursts; **Routing**: the voice engine and the priorities announced) or in **Configure → Extras** (the speakers and the escalation steps, as YAML):

```yaml
snooze_minutes: 30          # the Later button
snooze_alerts: true         # Later on the alerts too (always on the critical ones)
burst_count: 10             # past this many notifications of one source within burst_minutes… (0: off)
burst_minutes: 5            # …the next ones of the window are sent as one summary when it ends
tts_engine: tts.home_assistant_cloud   # default: the first TTS entity
tts_priorities: [critical]
tts_volume: 60              # the media players' volume for an announcement, in % (default: unset, their own)
tts_restore: true           # put each player back to its own volume afterwards
speakers:                   # a speaker announces when its presence entity is on, or, without one, when someone is home
  - speaker: media_player.kitchen_speaker
    presence: binary_sensor.kitchen_presence
  - speaker: assist_satellite.hall
escalation_steps:           # replaces the escalation of the Rules step when set
  - after: 5                # minutes since the previous step; a step without people goes to everyone…
  - after: 5
    on_call: true           # the person named by the on-call calendar's current event
  - after: 10
    channels: [notify.sms_gateway]   # …unless it only has channels: then only those
  - after: 10
    people: [person.alex]   # only these people
escalation_policies:        # named escalations, picked with `policy` when sending
  household:
    - after: 2
    - after: 5
      channels: [notify.sms_gateway]
  server:
    - after: 5
      people: [person.alex]
on_call_calendar: calendar.on_call
```

Announcements are never made during the quiet hours, unless critical. A media player that can announce (it pauses what it plays and resumes it afterwards) gets the sentence as an announcement; any other gets `tts.speak`. With `tts_volume` set, each player is set to it first and, unless `tts_restore` is off, put back to its own volume once the sentence is over — a player that cannot announce does not resume what it played. The volume is also in the **Routing** tab. A source is suggested for the digest in the **Statistics** tab when it sends 3 alerts and infos a day or more on average.

#### Escalation policies

Each policy has its own steps, with the same fields as `escalation_steps`. Pick one by its name when sending a critical notification:

```yaml
action: notify_hub.send
data:
  priority: critical
  policy: server
  people: person.alex       # the first alert
  title: Server
  message: The backup server does not answer
```

- A policy only says what happens while **nobody acknowledges**. The first alert still goes to `people` (everyone when left out): to wake only one person, give both `people` and `policy`.
- Without `policy`, the default escalation applies: `escalation_steps` when set, else the two delays and the SMS service of the Rules step.
- A name that does not exist, or a value that is not a name, uses the default escalation too, with a warning in the log. The other priorities ignore `policy`, as only critical notifications escalate.
- A notification put off with *Later* starts its policy again from the first step when it comes back.
- The panel's **Routing** tab lists the policies; the **Journal** shows the one a notification follows and its next step.

### Per person

In the **Routing** tab, a person's **Channels** editor also sets:

- **Language**: what the hub writes for them (the buttons, the digest, the `translations` given to send) — by default their Home Assistant profile's, else the server's;
- **Do not disturb**: an entity (a phone's focus sensor, an input boolean) — while it is on, their alerts and infos wait;
- **Own quiet hours**: a window of their own; their alerts and infos wait for its end, while the others get them at once;
- **Only when named**: optional per person; suppresses general deliveries — including critical broadcasts — unless the person is named explicitly in `people` or a source rule. **Do not notify this person** still takes precedence. Digests are built separately for each recipient and keep each message's requested audience. Explicitly targeted messages can reach someone away from home; shared channels such as speakers are configured separately.

Except when **Only when named** or **Do not notify this person** applies, critical notifications always go through.

### Sources

Every notification is filed under a **source**, shown in the journal and on the card:

- without `source`: the automation or script that called `notify_hub.send` is found, then the integration most of its entities belong to (helpers, templates and Home Assistant itself left aside) — a leak automation on ZHA sensors is filed under *Zigbee Home Automation*; an automation that only uses helpers is its own source
- `source: hue` (a loaded integration), `source: binary_sensor.kitchen_leak` (its integration) or any text (`source: Safety`)

Each source can be customized in the panel's **Sources** tab — also before its first notification, by picking the integration in the list — or as YAML in **Configure → Sources** (keyed by the integration domain, `automation.<id>` or the slug of the text):

```yaml
hue:
  name: Lights
  icon: mdi:lightbulb      # Android notification icon, journal and card
  color: "#f59e0b"         # Android notification accent, journal and card
  priority: digest         # forced priority (critical, alert, info, digest)
safety:
  priority: critical
  people: [person.alex]    # only these people (default: by priority and presence)
  ignore_quiet: true       # alerts and infos go through the quiet hours
  dedup_minutes: 0         # its own duplicate delay
garden:
  muted: true              # kept in the journal, sent to nobody (critical ones still sent)
doors:
  url: /lovelace/doors     # opened when tapped: a dashboard, https://…, app://… or entityId:… (a `url` given to send wins)
  channel: Doors           # Android notification channel: its sound and importance are set on the phone
washer:
  priority: digest
  conditions:              # Home Assistant conditions, as in an automation: every one must be true
    - condition: state
      entity_id: input_boolean.guests
      state: "off"
    - condition: time
      after: "08:00"
      before: "21:00"
```

**Conditions** decide when a source's routing applies: while they are true, the whole rule applies; while they are not, only its look does (name, icon, color, link, channel) and the notification is routed by the hub's own rules. They take every Home Assistant condition (`state`, `numeric_state`, `time`, `zone` — *Alex is at work* —, `template`, `and`, `or`, `not`…); a template gets the notification as `notification.title`, `notification.message`, `notification.priority`, `notification.source` and `notification.topic`. They are checked when saved (the panel's **Conditions** field takes them as YAML); a list that cannot be checked any more (an entity gone) counts as not met. A critical notification keeps the alarm channel whatever the source's `channel`.

The same tab (or step) turns on the **captured notifications**: persistent notifications (the sidebar bell, as infos, filed under the integration their id starts with) and new repairs (an alert for an error, an info for a warning, opening Settings → Repairs). Both are off by default. A persistent notification raised by one of the hub's own channels (`notify.persistent_notification` set as a person's channel, say) is not captured again, so it cannot loop.

#### Holding back the captured notifications

Some captured notifications are only passing: a repair asking for a restart after an update made by hand, resources missing for a moment while the integrations load, then back. Three options of the **Sources** step of the options (*Settings → Devices & services → Notify Hub → Configure*) keep them quiet, without hiding real problems:

- **Grace period after startup** (`capture_grace_minutes`, 0 by default): what is captured during these minutes after Home Assistant started waits until the end of it;
- **Delay before sending** (`capture_delay_minutes`, 0 by default): every captured notification waits this long;
- **Capture rules** (`capture_rules`, YAML): the first rule that matches wins.

A held notification is sent only if it is still there when its wait ends: a repair fixed or a notification dismissed meanwhile is dropped. A source whose rule forces the `critical` priority is never held back.

```yaml
- domain: hacs                   # the integration (optional)
  id: restart_required_*         # the repair's or the notification's id, * and ? as wildcards (optional)
  action: journal                # send (default), ignore, journal (kept in the journal only) or digest
- domain: spook
  delay_minutes: 10              # its own delay, instead of capture_delay_minutes
- kind: persistent               # repair or persistent (optional)
  id: "*login*"
  topic: auth_failure            # a shared topic: same incident from several sources, sent once
- domain: acme
  topic: auth_failure
```

A shared `topic` correlates notifications of different sources: the next ones on that topic within the duplicate delay (`dedup_minutes`) are kept in the journal as duplicates of the first.

### My notifications

Every user — not only the administrators — opens the **Notify Hub** panel to choose what the person linked to their account (*Settings → People*) receives: untick a priority (alert, info, digest) or a source to stop getting it. The tab also lists **what they received**, the unread ones marked (and counted on the tab), with *Mark all read*. Critical notifications always come through. A user who is not an administrator only sees this tab; the other tabs and their commands stay reserved to the administrators, and each user can only change their own choices.

An administrator picks a person in **View as** at the top of the tab to see and change that person's choices and inbox, for someone who does not open the panel themselves.

The choices apply after the routing above: when everyone at home turned a notification off, it goes on as when nobody is home (the people away who want it, or the digest); a notification nobody wants is kept in the journal as *unsubscribed*, and each person's digest only lists what they still want. The **Routing** tab shows what each person turned off.

### Migration assistant

The **Settings** tab's **Migration assistant** reads the automations and scripts made in the editor (`automations.yaml`, `scripts.yaml`) and lists every step that sends to a phone directly — `notify.mobile_app_…`, inside `choose`, `if`, `parallel` or `repeat` too — with the step the hub would use instead:

```yaml
# Now
- action: notify.mobile_app_alex_phone
  data:
    message: Front door open
    data:
      priority: high
# Through the hub
- action: notify.notify_hub
  data:
    message: Front door open
    target: [person.alex]   # the person that phone belongs to
    data:
      priority: alert       # priority: high → alert, a critical sound → critical
```

The title, the other keys of `data` and the step's own keys (`alias`, `enabled`…) are kept; the phone's link buttons (`URI`) become the hub's link buttons, and the other `push` keys of a critical one (a badge, a category) stay. **Rewrite** changes the steps ticked, after a copy of each file (`automations.yaml.notify_hub-<time>.bak` next to it), then reloads the automations or the scripts. A step is listed but left as it is when the hub would change what it does: `notify.notify` (it goes to the first phone found, where the hub would pick the people by its rules), another channel than a phone (a Telegram chat, an SMS service), a phone no person owns, buttons that fire an event, an action written as a template. A file that cannot be read (a `!secret` in it, a YAML error) is named instead of being taken as empty; an `!include` in it is written out in full by the rewrite, as the automation editor does. Automations kept elsewhere (packages, other included files) are not read.

### Entities

One device, **Notify Hub**, with the `notify.notify_hub` entity, the **Away mode** switch (`switch.notify_hub_away_mode`, for an automation to turn it on) and five sensors (named in Home Assistant's language):

| Sensor | What it counts |
|---|---|
| Sent today | Notifications delivered today |
| Waiting for the digest | Grouped for the next digest |
| Held by the quiet hours | Held until the quiet hours end |
| Duplicates avoided | Duplicates dropped over the last 7 days |
| Critical to acknowledge | Critical notifications not acknowledged yet (its attributes carry the card's data) |

### Card

```yaml
type: custom:notify-hub-card
```

The round button at the top right of the header opens the panel: the **Journal**, or **My notifications** with `mine: true` and for the users who are not administrators.

Every option is in the visual editor.

| Option | Default | Description |
|---|---|---|
| `title` | `Notify Hub` | Header title |
| `rows` | `4` | Latest notifications shown (1–8) |
| `mine` | `false` | Only what the person linked to the user received, the unread ones marked |
| `illustration_theme` | `auto` | Header illustration: `auto` (follows the theme), `day` or `night` |
| `animations` | `true` | The animations and the transitions: `false` stops everything that moves in this card, as the reduced motion setting of the system does for all of them |
| `entity` | found | The hub's *Critical to acknowledge* sensor (found by itself) |
| `language` | Home Assistant's | Force another language |

## Screenshots

### Card

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/card.png" alt="Card" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/card-dark.png" alt="Card, dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/card-alert.png" alt="Card, critical notification" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/card-alert-dark.png" alt="Card, critical notification, dark" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/card-mine.png" alt="Card, my inbox" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/card-mine-dark.png" alt="Card, my inbox, dark" width="400"> |

### Panel

| Tab | Light | Dark |
|---|---|---|
| Journal | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/panel-journal.png" alt="Journal" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/panel-journal-dark.png" alt="Journal, dark" width="400"> |
| Routing | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/panel-routing.png" alt="Routing" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/panel-routing-dark.png" alt="Routing, dark" width="400"> |
| Rules | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/panel-rules.png" alt="Rules" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/panel-rules-dark.png" alt="Rules, dark" width="400"> |
| Sources | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/panel-sources.png" alt="Sources" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/panel-sources-dark.png" alt="Sources, dark" width="400"> |
| Statistics | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/panel-stats.png" alt="Statistics" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/panel-stats-dark.png" alt="Statistics, dark" width="400"> |
| My notifications | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/panel-mine.png" alt="My notifications" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/panel-mine-dark.png" alt="My notifications, dark" width="400"> |
| Settings | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/panel-settings.png" alt="Settings" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/panel-settings-dark.png" alt="Settings, dark" width="400"> |
| On a phone | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/phone.png" alt="On a phone" width="260"> | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/phone-dark.png" alt="On a phone, dark" width="260"> |
| On a phone, tall header | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/phone-tall.png" alt="On a phone, tall header" width="260"> | <img src="https://raw.githubusercontent.com/juju35/ha-notify-hub/main/screenshots/phone-tall-dark.png" alt="On a phone, tall header, dark" width="260"> |

## How it works

1. An automation calls `notify_hub.send`.
2. A notification whose `resolve_when` is already true is journaled as resolved; a duplicate of a recent notification (same topic, or same title and message, within the duplicate window) is journaled and dropped; past the burst threshold of its source, it waits for the burst summary.
3. The people concerned are worked out (those asked, else everyone; for `alert` and `info`, only those at home when someone is).
4. `digest` always waits for the next digest time, and so does `info` when nobody is home (unless the away mode is on); during the quiet hours, `alert` and `info` are held — and, per person, during their own quiet hours or *do not disturb*.
5. Otherwise it goes to each person's phones, in their language, and is announced on the speakers when its priority asks for it. A phone without cloud push (the Companion app without Google services, F-Droid's *minimal* one) only gets notifications while it is connected to Home Assistant: for someone with no other channel, they wait as *Phone offline* and go when it connects, for 24 hours at most. A `critical` notification carries an Acknowledge button and starts the escalation; a `tag` replaces the previous notification with that tag.
6. Every 30 seconds, the hub releases what the quiet hours held, sends the digests and the burst summaries that are due, wakes the snoozed notifications, escalates, resolves what `resolve_when` says is over and prunes the journal.

## Development

The frontend source is split into ES modules under `src/notify-hub-panel/` (entry `src/notify-hub-panel/index.js`), `src/notify-hub-card/` (entry `src/notify-hub-card/index.js`). `node scripts/build-frontend.mjs` (or `npm run build`) assembles them into `custom_components/notify_hub/frontend/notify-hub-panel.js`, `custom_components/notify_hub/frontend/notify-hub-card.js`, not committed: build before the tests, the screenshots and the release. Modules share one scope once assembled, so top-level names stay unique; a new module must be listed in its `index.js`.

```bash
npm ci && npm run build          # assembles the panel and the card from src/ (not committed)
pip install -r requirements_test.txt && pytest
node scripts/split-frontend.mjs --check   # the translation split the release makes
pip install playwright pillow && playwright install chromium
python scripts/screenshots.py    # renders the stills and the GIF (needs ffmpeg) into screenshots/
python scripts/layout_check.py   # the card and the panel patch their DOM in place on state updates
```

### Releasing

1. Bump the version in `custom_components/notify_hub/manifest.json`, `const.py` (`VERSION`) and the version constants of `src/notify-hub-panel/base.js` and `src/notify-hub-card/card.js` (the **Version consistency** check compares them)
2. Add a `## <version>` section at the top of [CHANGELOG.md](https://github.com/juju35/ha-notify-hub/blob/main/CHANGELOG.md)
3. Merge to `main`, then run the **Release** workflow by hand (`gh workflow run release.yml`): it creates the tag and the GitHub release with the changelog section as notes

## Translations

The integration, the panel and the card follow the language of Home Assistant (the card's `language` option can force another one). In the release, the card file keeps English only; each other language is a small file next to it, loaded when needed. Currently supported:

| Language | Code |
|---|---|
| English | `en` |
| Français | `fr` |
| Deutsch | `de` |
| Español | `es` |
| Српски | `sr` |
| Srpski (latinica) | `sr-Latn` |
| Italiano | `it` |
| Nederlands | `nl` |
| Português (Portugal) | `pt` |
| Polski | `pl` |
| Română | `ro` |
| Dansk | `da` |
| Svenska | `sv` |
| Български | `bg` |
| Русский | `ru` |
| Українська | `uk` |
| Magyar | `hu` |
| Slovenčina | `sk` |
| Čeština | `cs` |
| Slovenščina | `sl` |
| Latviešu | `lv` |
| Ελληνικά | `el` |

Brazilian Portuguese (`pt-BR`): pt-BR uses the European Portuguese texts.

Contributions for additional languages are welcome!

## License

[MIT](https://github.com/juju35/ha-notify-hub/blob/main/LICENSE)

## Support

If you find this project useful, you can support its development:

<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="50"></a>
