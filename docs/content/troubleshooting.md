---
title: Troubleshooting
order: 10
icon: mdiLifebuoy
subtitle: The usual questions, and what to do.
---

> [!SUMMARY]
> Didn't get a notification? Look it up in the **Journal**: its status says why — held for the night, kept for the digest, duplicate, turned off. Below, the usual cases.

## I didn't receive a notification

Find it in the **Journal** and read its status:

- *Held* — the quiet hours: it comes when they end.
- *In the digest* — a digest priority, or an info while nobody was home.
- *Duplicate* — the same notification came a moment before.
- *Turned off by the recipients* — the people concerned unticked it in **My notifications**.
- *Nobody to notify* — no person had a channel: see the **Routing** tab.

## A person gets nothing

In **Routing**, check that they have a channel. If not, their Companion app isn't linked to their person (*Settings → People*): link it, or pick their phone by hand.

## Someone at home is treated as away

Their phone's location is wrong. In **Routing → Presence**, pick another entity for them: a room presence sensor, an input boolean, a device tracker.

## The notification stays on my phone

Clearing and the **Acknowledge** button need the Companion app. Another notify service (SMS, Telegram…) cannot remove a message once sent.

## An integration notifies twice

It both posts a persistent notification and calls `notify.notify_hub`, with the captured notifications on. Use one or the other, not both.

## Something else

Download the diagnostics (**Settings → Devices & services → Notify Hub → ⋮ → Download diagnostics**) and open an [issue](https://github.com/juju35/ha-notify-hub/issues) with it.
