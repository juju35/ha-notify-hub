---
title: Priorities and rules
order: 3
icon: mdiSortVariant
subtitle: How the hub decides who gets a notification, and when.
---

> [!SUMMARY]
> You give each notification a **priority**; the hub does the rest. **Critical** goes to everyone, at once, until someone acknowledges it. **Alert** and **info** go to the people at home and wait for the end of the night. **Digest** always waits for the next grouped message.

## The four priorities

| Priority | Who gets it | When | Example |
|---|---|---|---|
| **critical** | Everyone concerned, at home or not | At once, even during the quiet hours, with the critical sound and an **Acknowledge** button | Water leak, smoke, freezer warming up |
| **alert** | The people at home (everyone when nobody is) | At once, but held during the quiet hours | The garage door left open |
| **info** | The people at home | Held during the quiet hours; with nobody home, kept for the digest | The washing machine is done |
| **digest** | Everyone concerned | Always grouped, at the digest times | A low battery, an update available |

> [!EXAMPLE]
> You're both at work when the washing machine finishes (an **info**): nobody is home, so the hub keeps it for the 19:00 digest instead of disturbing you. If you'd rather get it anyway, turn on the **Away mode** in the **Rules** tab.

## Quiet hours

From 22:00 to 07:00 by default, only the **critical** notifications go through. Alerts and infos are held and delivered when the quiet hours end.

Each person can also have **their own** quiet hours, or a *do not disturb* entity: see [Reminders, buttons and more](smarter.md#each-persons-own-quiet-hours-and-language).

## Duplicates

The same notification — the same **topic**, or the same title and message — within 10 minutes is sent once; the others are only written in the journal.

> [!EXAMPLE]
> A door sensor bounces and your automation fires three times in a minute: you get one notification, and the journal shows two *duplicates*.

## Digests

At 08:00 and 19:00 by default, one notification groups everything waiting: the *digest* messages, and the infos kept while nobody was home. Each recipient's digest is built separately and keeps each message's requested recipients. **Send the digest now** in the panel sends it at once.

## Escalation of the critical ones

A critical notification nobody acknowledges:

1. after **5 minutes**, is sent again to everyone;
2. **5 minutes later** (10 minutes after the first alert), goes to the SMS service you chose (if any).

It stops as soon as someone taps **Acknowledge** — on the phone, on the card or in the panel — and the notification is then cleared on every phone.

One kind of problem needs another escalation? Give it a name and pick it when sending: see [A different escalation per notification](smarter.md#a-different-escalation-per-notification).

## Changing the rules

In the panel (or with the integration's **Configure** button): the **Rules** tab holds the quiet hours, the duplicate delay, the digest times and the away mode; the **Settings** tab holds the escalation delays, the SMS service and how many days the journal is kept.
