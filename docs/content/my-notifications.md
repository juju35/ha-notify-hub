---
title: My notifications
order: 8
icon: mdiAccountCheckOutline
subtitle: Each person chooses what they receive.
---

> [!SUMMARY]
> Every user — not only the administrators — opens the **Notify Hub** panel to choose what *they* receive: untick a priority or a source to stop getting it. Critical notifications always come through.

## How to use it

1. Open **Notify Hub** in the sidebar: a user who is not an administrator lands directly on **My notifications**.
2. Untick the priorities (alert, info, digest) or the sources you don't want.

It needs a person linked to your account (*Settings → People*); otherwise an administrator links one.

![My notifications](shot:panel-mine|700)

> [!EXAMPLE]
> Sam doesn't care about the garden. Sam unticks the *Garden* source: the watering messages still reach the rest of the family, but no longer Sam's phone. The freezer's critical alert still reaches everyone.

## Setting it up for someone else

An administrator chooses a person in **View as**, at the top of the tab, to see and change that person's choices and what they received — handy for a child or a grandparent who never opens the panel. **Me** comes back to your own.

> [!EXAMPLE]
> Grandma only wants the critical ones. You pick her in **View as** and untick alert, info and digest: done, without her opening Home Assistant.

## What happens then

- When everyone at home turned a notification off, it goes on as when nobody is home: to the people away who want it, or into the digest.
- A notification nobody wants is kept in the journal as *turned off by the recipients*.
- Each person's digest only lists what they still want.
- The **Routing** tab shows the administrators what each person turned off.

## What I received

Under the choices, the notifications you received, newest first; the unread ones have a dot and are counted on the tab. **Mark all read** clears them. The card can show the same list on a dashboard (`mine: true`, see [The card](cards.md)).

> [!EXAMPLE]
> Back from a weekend away, Sam opens **My notifications**: *3 unread* — the doorbell with its snapshot, the freezer reminder, the digest.
