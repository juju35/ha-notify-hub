---
title: Sending
order: 4
icon: mdiSend
subtitle: Send from your automations, or let other integrations go through the hub.
---

> [!SUMMARY]
> In your automations, call `notify_hub.send` with a message and a priority. For an integration that only asks for a notify service, pick `notify.notify_hub`. Either way, the hub's rules apply.

## From an automation: `notify_hub.send`

Only `message` is needed; everything else is optional.

```yaml
action: notify_hub.send
data:
  message: "Leak detected under the kitchen sink"
  title: "Water leak"
  priority: critical
  topic: leak_kitchen   # what counts as "the same notification" for the duplicates
  people:               # everyone when left out
    - person.alex
  url: /lovelace/home   # opened when the notification is tapped
```

| Field | What it's for |
|---|---|
| `priority` | `critical`, `alert`, `info` or `digest` (see [Priorities and rules](priorities.md)) |
| `topic` | A name for the event, so that repeats are recognised as duplicates |
| `people` | Only these people (otherwise, as the priority says) |
| `source` | Where it comes from, if you want to say it yourself (see [Sources](sources.md)) |
| `url` | The page opened when the notification is tapped |
| `actions` | Up to three buttons: an action to run or a link (see [Reminders, buttons and more](smarter.md)) |
| `camera` / `image` | A camera snapshot taken now, or a picture, shown in the notification |
| `tag` | A new notification with the same tag replaces this one |
| `policy` | The named escalation a critical notification follows (see [Reminders, buttons and more](smarter.md#a-different-escalation-per-notification)) |
| `resolve_when` | An entity and a state: once true, the notification clears itself |
| `speak` | Say it aloud on the speakers (`true`), or never (`false`) |
| `translations` | The title and message in other languages, for each person's language |

> [!EXAMPLE]
> A full automation: when the freezer warms up, a critical notification for everyone.
>
> ```yaml
> triggers:
>   - trigger: numeric_state
>     entity_id: sensor.freezer_temperature
>     above: -12
>     for: "00:10:00"
> actions:
>   - action: notify_hub.send
>     data:
>       title: "Freezer"
>       message: "The freezer is at {{ states('sensor.freezer_temperature') }} °C"
>       priority: critical
>       topic: freezer_warm
> ```

The action returns the journal entry (`id`, `status`, `people`, `source`), so a script can wait for someone to acknowledge.

## From another integration: `notify.notify_hub`

Many integrations only ask for a **notify service** to send their alerts to. Pick **`notify.notify_hub`** there: their messages then go through the hub like any other, filed under the integration that sent them.

```yaml
action: notify.notify_hub
data:
  title: "Low battery"
  message: "Kitchen sensor at 5 %"
  data:
    priority: alert     # info when left out
    topic: battery_kitchen
```

The extras above (`actions`, `camera`, `tag`, `policy`, `resolve_when`…) can go in this `data` too.

When the alert is over, the sender can take its notification back the way it would on a phone: `message: clear_notification` with the notification's `tag`. Nothing is sent; the open notifications with that tag are resolved (off the phones, no more reminders).

> [!EXAMPLE]
> The front door is locked again, so the "lock open" alert stops reminding you:
> ```yaml
> action: notify.notify_hub
> data:
>   message: clear_notification
>   data:
>     tag: front_door_lock
> ```

There is also a `notify.notify_hub` **entity**, for what uses `notify.send_message` (sent as an info).

> [!TIP]
> An integration that can't pass a priority? Give its **source** a forced priority in the panel: see [Sources](sources.md).

## Other actions

| Action | What it does |
|---|---|
| `notify_hub.acknowledge` | Acknowledges one critical notification (`id`), or all of them |
| `notify_hub.send_digest` | Sends the digest now |
| `notify_hub.snooze` | Remind me later: clears a notification (`id`) and sends it again after `minutes` |
| `notify_hub.resolve` | Marks a notification (`id`), or every open one with a `tag`, resolved: cleared from the phones, no more escalation |

Each notification also fires a `notify_hub_notification` event, for your own automations; what happens to it next (acknowledged, snoozed, resolved, escalated, a button pressed) fires its own event, also offered as a device trigger — see [Reminders, buttons and more](smarter.md#for-your-automations).
