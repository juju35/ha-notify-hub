---
title: The panel
order: 7
icon: mdiViewDashboardOutline
subtitle: A tour of the Notify Hub page in the sidebar, tab by tab.
---

> [!SUMMARY]
> The **Journal** shows every notification and what happened to it. The other tabs set who gets what: **Routing** (people and phones), **Rules**, **Sources** and **Settings**; **Statistics** shows what was sent and which source is too noisy. Every user also has **My notifications**.

The panel is for administrators; other users only see [My notifications](my-notifications.md). A red badge on the sidebar entry shows while a critical notification waits for an acknowledgement.

## Journal

Every notification of the last days: its message, source, people, time and status — sent, held, in the digest, duplicate, snoozed, resolved, waiting for an acknowledgement… Filter by status or source. From here, **Acknowledge** or put **Later** a critical one, and press the buttons a notification carries.

![Journal](shot:panel-journal|700)

> [!TIP]
> "Why didn't I get it?" — the status in the journal answers: *held* (quiet hours), *in the digest*, *duplicate*, *turned off by the recipients*…

## Routing

Each person with their phones (found automatically, or set by hand), their presence and what they turned off. Their **Channels** editor also sets their **language**, a **do not disturb** entity and **their own quiet hours**. Tick **Only when named** for someone who only wants messages addressed to them (general deliveries, including critical broadcasts, stay silent unless they are named in `people` or a source rule). Tick **Do not notify this person** for an account that should never receive anything.

The right column shows the escalation (its steps and who is on call, when set) and the **voice announcements**: the speakers (green when their room is occupied now), the voice engine and the priorities said aloud.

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

The escalation of the critical ones and the SMS service, how many days the journal is kept, **Hide the top bar**, and the **Info test**, **Critical test** and **Send the digest now** buttons.

![Settings](shot:panel-settings|700)
