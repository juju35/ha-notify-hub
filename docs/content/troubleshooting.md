---
title: Troubleshooting
order: 11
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
- *Phone offline* — the phone wasn't connected to Home Assistant and can't be reached through the cloud: it comes when the phone connects, within 24 hours (see below).
- *Snoozed* — someone tapped **Later**: it comes back after the delay.
- *Resolved* — its `resolve_when` came true (or a newer one with the same tag replaced it).
- *In a burst summary* — its source sent many in a row: they arrive as one summary.
- Held for *you* only — your own quiet hours or *do not disturb* (**Routing**).

## Notifications only come when I open the app

The Companion app without Google services (F-Droid's *minimal* version, a phone without the Play Store) has no cloud push: Home Assistant reaches it only over its own connection. In the app, open **Settings → Companion app → your server** and set **Persistent connection** to **Always**, then exclude the app from the phone's battery optimization. Until the phone connects, its notifications wait as *Phone offline*.

> [!TIP]
> Give that person a second channel in **Routing** (Telegram, a tablet) so that a notification reaches them meanwhile.

## A person gets nothing

In **Routing**, check that they have a channel, and check that neither **Do not notify this person** nor **Only when named** (for general broadcasts) is ticked. If they have no channel, their Companion app isn't linked to their person (*Settings → People*): link it, or pick their phone by hand.

## Someone at home is treated as away

Their phone's location is wrong. In **Routing → Presence**, pick another entity for them: a room presence sensor, an input boolean, a device tracker.

## The notification stays on my phone

Clearing and the **Acknowledge** button need the Companion app. Another notify service (SMS, Telegram…) cannot remove a message once sent.

## No image in the notification

`camera` snapshots are served by your Home Assistant to signed-in users: the phone must reach your Home Assistant (and its Companion app be signed in) to load them. If the snapshot fails, the camera's live picture is used instead.

## Nothing is said on the speakers

Check, in **Routing → Voice announcements**, that a speaker is listed and green (its room occupied), that a voice engine is picked and that the priority is ticked. Nothing is said during the quiet hours, unless critical.

## A source's settings don't apply

Its **Conditions** are false right now (or can no longer be checked: an entity renamed or removed). Open the source in the **Sources** tab, check the conditions, and save again: a mistake is refused with its reason.

## The volume stays changed after an announcement

**Put the volume back** is off, or the speaker took longer than the sentence. Turn the switch on in **Routing → Voice announcements**; leave **Announcement volume** empty to never touch the volume.

## An integration notifies twice

It both posts a persistent notification and calls `notify.notify_hub`, with the captured notifications on. Use one or the other, not both.

## Something else

Download the diagnostics (**Settings → Devices & services → Notify Hub → ⋮ → Download diagnostics**) and open an [issue](https://github.com/juju35/ha-notify-hub/issues) with it. It holds no text of your notifications, and numbers in place of the people and phones.
