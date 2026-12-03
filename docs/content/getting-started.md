---
title: Getting started
order: 2
icon: mdiRocketLaunchOutline
subtitle: Install Notify Hub and send your first notification.
---

> [!SUMMARY]
> Install, add the integration — there is nothing to fill in — check that each person has their phone, send a test. Five minutes.

## Before you begin

You need:

- **Home Assistant 2024.12** or newer
- The **[Companion app](https://companion.home-assistant.io)** on each phone, signed in with the account of a **person** of Home Assistant (*Settings → People*): that is how the hub finds whose phone is whose

## 1. Install

<p><a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&amp;repository=ha-notify-hub&amp;category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Add to the Marketplace" width="230" height="40"></a></p>

Click the button, then **Install**, and **restart Home Assistant**. Without the button: **Settings → Marketplace → Add from link**, add `https://github.com/juju35/ha-notify-hub` as an **Integration**.

## 2. Add the integration

<p><a href="https://my.home-assistant.io/redirect/config_flow_start/?domain=notify_hub"><img src="https://my.home-assistant.io/badges/config_flow_start.svg" alt="Add integration" width="230" height="40"></a></p>

Or **Settings → Devices & services → Add integration → Notify Hub**. Everything has a default: confirm, and a **Notify Hub** entry appears in the sidebar.

## 3. Check the people

Open **Notify Hub → Routing**. Each person is listed with the phones found for them.

- A person with **no channel**? Their Companion app isn't linked to their person: fix it in *Settings → People*, or pick a channel by hand.
- An account that should never be notified (a wall tablet, a technical account)? Tick **Do not notify this person**.

## 4. Send a test

In the panel's **Settings** tab, click **Info test**, then **Critical test**. The critical one rings even in silent mode and carries an **Acknowledge** button: tap it, the notification disappears from every phone.

## 5. Use it in an automation

Replace your `notify.mobile_app_…` actions with:

```yaml
action: notify_hub.send
data:
  message: "The washing machine is done"
  priority: info
```

That's it: the hub now decides who receives it and when.

> [!TIP]
> Some integrations ask for a notify service to send their alerts: pick `notify.notify_hub` there, and their messages follow the same rules. See [Sending](sending.md).
