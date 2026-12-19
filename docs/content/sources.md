---
title: Sources
order: 6
icon: mdiSourceBranch
subtitle: Where each notification comes from, and how to tune an integration.
---

> [!SUMMARY]
> Every notification is filed under a **source** — usually the integration it comes from, found by itself. Customise a source to give it a name and an icon, a link and an Android channel, force its priority, limit who receives it, or mute it — always, or only while conditions of your own are true.

## How a source is found

- **Without `source`**: the hub looks at the automation that sent the notification, then at the integration most of its entities belong to.
- **With `source`**: an integration (`source: hue`), an entity (its integration) or any text (`source: Safety`).

> [!EXAMPLE]
> Your leak automation uses Zigbee sensors (ZHA): its notifications are filed under *Zigbee Home Automation*, without you writing anything.

## Customising a source

In the **Sources** tab, click **Customize** on a source — or pick an integration in the list to set it up before its first notification:

| Setting | What it does |
|---|---|
| Name, icon, color | How it shows in the journal, on the card and on Android |
| Link when tapped | A dashboard or a page opened when you tap one of its notifications |
| Android channel | Its own channel on Android phones: choose its sound and importance in the phone's settings |
| Priority | Forces a priority, whatever was sent |
| Only these people | Sends it only to them |
| Duplicate delay | Its own delay (empty: the hub's) |
| Through the quiet hours | Its alerts and infos are not held at night |
| Muted | Kept in the journal, sent to nobody (critical ones still go through) |
| Conditions (YAML) | When the settings above apply (see below) |

> [!EXAMPLE]
> Your lights integration sends a message every time a bulb is unreachable. Give its source the **digest** priority: you now get one summary at 19:00 instead of ten pings a day.

> [!TIP]
> Give your doors source the channel `Doors` and the link `/lovelace/doors`: on your Android phone, set that channel to a door chime once (Settings → Notifications), and a tap on a door notification opens the doors dashboard.

## Conditions

A source's settings can apply only at some times: write Home Assistant conditions in its **Conditions** field, as in an automation. While they are true, the whole customisation applies; while they are not, only the look (name, icon, color, link, channel) does, and the notification follows the hub's own rules.

> [!EXAMPLE]
> The washing machine source gets the **digest** priority with this condition: while you have guests, the end of a cycle waits for the evening summary; the rest of the time it comes at once.
>
> ```yaml
> - condition: state
>   entity_id: input_boolean.guests
>   state: "on"
> ```

> [!NOTE]
> Every kind of condition works: a state, a time, a zone (*Alex is at work*), a template, and `and` / `or` / `not`. A template can read the notification as `notification.message`, `notification.title` or `notification.priority`. The conditions are checked when you save; conditions that can no longer be checked (an entity removed) count as false.

## Captured notifications

In the same tab, two switches (off by default) send through the hub what Home Assistant posts itself:

- **Persistent notifications** (the sidebar bell), as infos;
- **New repairs**: an alert for an error, an info for a warning.

Some of them only pass by — a repair asking for a restart right after an update, resources missing while Home Assistant starts. In **Configure → Sources**, a **grace period after startup**, a **delay before sending** and **capture rules** keep them quiet: a held notification is sent only if it is still there when its wait ends.

The full syntax of the capture rules is in the [README](https://github.com/juju35/ha-notify-hub#holding-back-the-captured-notifications).
