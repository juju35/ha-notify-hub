---
title: Welcome
order: 1
icon: mdiBookOpenPageVariantOutline
subtitle: Start here — what Notify Hub does and how it decides.
---

<p class="btn-row"><a class="btn" href="getting-started.md">Get started in 5 minutes</a><a class="btn ghost" href="https://github.com/juju35/ha-notify-hub#readme">Full reference</a></p>

> [!SUMMARY]
> Notify Hub puts **one hub in front of all your notifications**. Your automations just say *what* happened and *how important* it is; the hub decides **who** gets it, on **which phone** and **when** — no messages at night, no duplicates, the small things grouped in a digest, and the urgent ones repeated until someone answers.

## What Notify Hub does

Without it, each automation sends to a list of phones (`notify.mobile_app_…`) that you keep up to date by hand, and everybody gets everything, at any hour. With it, each automation calls **one** action, `notify_hub.send`, with a priority. The hub then applies the same rules everywhere:

- **People, not phones**: it finds each person's phones by itself.
- **Quiet hours**: nothing but the critical at night; the rest waits for the morning.
- **No duplicates**: the same message twice in 10 minutes is sent once.
- **Digests**: the small things arrive grouped, twice a day.
- **Escalation**: a critical message nobody acknowledges is sent again to everyone, then by SMS.
- **Smarter messages**: a *Later* button, buttons that act, camera snapshots, messages that clear themselves once the problem is gone, voice announcements, each person's own quiet hours and language.

![The Notify Hub panel, journal](shot:panel-journal|700)

## A night with Notify Hub

| Time | What happens | What the hub does |
|---|---|---|
| 21:00 | The washing machine is done | An **info**: sent to the people at home |
| 23:15 | A sensor battery is low | An **info** during the quiet hours: held until 07:00 |
| 23:16 | The same battery message again | A **duplicate**: written in the journal, not sent |
| 02:40 | Water leak under the sink | A **critical**: sent at once to everyone, with the critical sound, through the quiet hours |
| 02:45 | Nobody tapped **Acknowledge** | Sent again to everyone |
| 02:46 | You tap **Acknowledge** | The notification disappears from every phone |
| 07:00 | The quiet hours end | The battery message is delivered |
| 08:00 | Digest time | One notification groups the day's *digest* messages |

## Where to start

| You want to… | Read |
|---|---|
| Install it and send a first notification | [Getting started](getting-started.md) |
| Understand the four priorities | [Priorities and rules](priorities.md) |
| Send from your automations or from other integrations | [Sending](sending.md) |
| Add buttons, images, reminders or voice | [Reminders, buttons and more](smarter.md) |
| Tune an integration that notifies too much | [Sources](sources.md) |
| Find your way around the panel | [The panel](panel.md) |
| Let each person choose what they receive | [My notifications](my-notifications.md) |
| Show today's notifications on a dashboard | [The card](cards.md) |
| Understand a word of this guide | [Words used](glossary.md) |
| Fix something | [Troubleshooting](troubleshooting.md) |
