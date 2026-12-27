---
title: The panel
order: 7
icon: mdiViewDashboardOutline
subtitle: A tour of the Notify Hub page in the sidebar, tab by tab.
---

> [!SUMMARY]
> The **Journal** shows every notification and what happened to it. The other tabs set who gets what: **Routing** (people and phones), **Rules**, **Sources** and **Settings**; **Statistics** shows what was sent and which source is too noisy. Every user also has **My notifications**.

The panel is for administrators; other users only see [My notifications](my-notifications.md). A red badge on the sidebar entry shows while a critical notification waits for an acknowledgement.

Each tab has its own illustrated header, which shows the state of the hub: a red beacon lights while a critical notification waits, *z z z* shows during the quiet hours. The one of **Statistics** draws your last seven days: a pile of letters per day and the ring of the priorities.

> [!EXAMPLE]
> A water leak is not acknowledged yet: whatever the tab open, the beacon is lit; in **Rules** the light is red and the barrier open.

## Journal

Every notification of the last days: its message, source, people, time and status — sent, held, in the digest, duplicate, snoozed, resolved, waiting for an acknowledgement… Filter by status or source. From here, **Acknowledge** or put **Later** a critical one, and press the buttons a notification carries.

![Journal](shot:panel-journal|700)

> [!TIP]
> "Why didn't I get it?" — the status in the journal answers: *held* (quiet hours), *in the digest*, *duplicate*, *turned off by the recipients*…

## Routing

Each person with their phones (found automatically, or set by hand), their presence and what they turned off. Their **Channels** editor also sets their **language**, a **do not disturb** entity and **their own quiet hours**. Tick **Only when named** for someone who only wants messages addressed to them (general deliveries, including critical broadcasts, stay silent unless they are named in `people` or a source rule). Tick **Do not notify this person** for an account that should never receive anything.

The right column shows the escalation (its steps and who is on call, when set, with a line for each named policy) and the **voice announcements**: the speakers (green when their room is occupied now), the voice engine and the priorities said aloud.

![Routing](shot:panel-routing|700)

> [!EXAMPLE]
> Your teenager's phone often loses GPS, so the hub thinks they're away. Under **Presence**, pick the room presence sensor of their bedroom: on means at home.

## Rules

What each priority does, the quiet hours, the duplicate delay, the digest times and the away mode. See [Priorities and rules](priorities.md). Below, **Reminders and bursts**: the delay of the **Later** button, whether alerts get it too, and the burst threshold.

![Rules](shot:panel-rules|700)

## Sources

The integrations and automations that send notifications, how many in 7 days, and their customisation. See [Sources](sources.md).

![Sources](shot:panel-sources|700)

## Statistics

The last 7 or 30 days: how many notifications, how many critical ones and how fast they were acknowledged, the notifications per day and per priority, and each source's share. A noisy source — 3 alerts and infos a day or more on average — gets a **Send to the digest** button: one click and its messages arrive grouped.

![Statistics](shot:panel-stats|700)

> [!EXAMPLE]
> The Statistics tab shows *Doors* sent 41 notifications this week, mostly the back door bouncing. **Send to the digest**: they now arrive twice a day, in one message.

## Settings

The escalation of the critical ones and the SMS service, how many days the journal is kept, **Hide the top bar**, **Header on phones: Tall** (118 px, with the scene under the title), the **Info test**, **Critical test** and **Send the digest now** buttons, and the **Migration assistant**.

### Migration assistant

Already have automations that send to your phones one by one? **Find** lists every step that sends to a phone directly (`notify.mobile_app_…`) with what it becomes through the hub: `notify.notify_hub`, the same message, and the person that phone belongs to. Tick the steps, then **Rewrite**: a copy of the file is kept next to it, and the automations are reloaded.

> [!EXAMPLE]
> *Front door left open* sends to `notify.mobile_app_alex_phone` with `priority: high`. After **Rewrite**, it goes to `notify.notify_hub` for Alex as an **alert** — held at night, escalated like the others, in the journal.

> [!NOTE]
> A step that the hub would change is listed but left alone, with the reason: `notify.notify` (its recipients would change), a channel that is not a phone (a Telegram chat), a phone nobody owns, buttons that fire an event. A file that cannot be read (a `!secret` in it) is named. Only the automations and scripts made in the editor are read (`automations.yaml`, `scripts.yaml`).

![Settings](shot:panel-settings|700)
