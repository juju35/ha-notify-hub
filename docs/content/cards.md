---
title: The card
order: 8
icon: mdiCardsOutline
subtitle: Today's notifications on a dashboard.
---

> [!SUMMARY]
> One card, nothing to install: today's figures and the latest notifications, with the **Acknowledge** button when something critical waits. Its bell rings when a critical notification waits.

## Add the card

Edit a dashboard → **Add card** → search for *Notify Hub*. Or in YAML:

```yaml
type: custom:notify-hub-card
```

![Notify Hub card](shot:card|400)

When a critical notification waits, the card shows it with its **Acknowledge** button:

![Card with a critical notification](shot:card-alert|400)

## Options

Every option is in the visual editor.

| Option | Default | What it does |
|---|---|---|
| `title` | `Notify Hub` | The header title |
| `rows` | `4` | How many latest notifications (1–8) |
| `illustration_theme` | `auto` | The header at night with a dark theme, by day otherwise; or force `day` / `night` |

> [!EXAMPLE]
> On the hallway tablet, a card with `rows: 2`: anyone walking by sees the last two messages and can acknowledge a leak alert.

## The sensors

The hub also creates five sensors you can use anywhere: **Sent today**, **Waiting for the digest**, **Held by the quiet hours**, **Duplicates avoided** and **Critical to acknowledge**.
