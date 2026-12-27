---
title: Words used
order: 10
icon: mdiAlphabeticalVariant
subtitle: The words of this guide and of the panel, in plain language.
---

> [!SUMMARY]
> The few words Notify Hub uses, in plain language, with an example each.

## Glossary

| Word | Meaning | Example |
|---|---|---|
| **Priority** | How important a notification is: critical, alert, info or digest | A leak is critical, a finished wash is an info |
| **Quiet hours** | Hours when only the critical ones are sent | 22:00 – 07:00 |
| **Held** | Waiting for the end of the quiet hours | A low battery at 23:00, delivered at 07:00 |
| **Digest** | One notification that groups the small things, at set times | 08:00 and 19:00 |
| **Duplicate** | The same notification again within the duplicate delay: not sent | A door that bounces three times |
| **Topic** | A name you give an event so that its repeats are recognised | `leak_kitchen` |
| **Acknowledge** | "I've seen it": stops the escalation and clears the notification on every phone | You tap it on your phone at 02:46 |
| **Escalation** | A critical notification sent again to everyone, then by SMS, while nobody acknowledges | Again at 5 min, SMS 10 min later |
| **Policy** | An escalation with a name, picked for one critical notification | `household`: everyone, then an SMS |
| **Source** | Where a notification comes from: an integration, an automation or a text | *Zigbee Home Automation* |
| **Muted** | A source kept in the journal but sent to nobody (critical ones still go through) | The garden watering |
| **Away mode** | With nobody home, infos go to everyone instead of the digest | On during a weekend away |
| **Channel** | Where a person receives: their phone's Companion app, or another notify service | `notify.mobile_app_alex_phone` |
| **Later** | Remind me later: off the phones now, back after a delay (30 min by default) | The dishwasher salt, put off until you're in the kitchen |
| **Resolved** | Over by itself: its condition came true, or a newer one with the same tag replaced it | The garage door closed |
| **Tag** | A name that makes a new notification replace the previous one | `washing_machine` |
| **Burst** | Many notifications of one source in a few minutes, sent as one summary | *12 more notifications from Frigate* |
| **Do not disturb** | A person's own quiet: their alerts and infos wait | A phone's focus mode |
| **On call** | The person named by the on-call calendar, for an escalation step | Alex this week |
| **Conditions** | Home Assistant conditions on a source: its settings apply only while they are true | Only while guests are here |
| **Android channel** | A category of notifications on an Android phone, with its own sound and importance | `Doors` with a chime |
| **Migration** | Rewriting automations that send to phones directly so they go through the hub | `notify.mobile_app_…` → `notify.notify_hub` |
| **Captured** | Home Assistant's own notifications and repairs sent through the hub | "Restart required" after an update |
