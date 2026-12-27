---
title: Reminders, buttons and more
order: 5
icon: mdiGestureTapButton
subtitle: Later buttons, your own buttons, images, notifications that clear themselves, voice, and more.
---

> [!SUMMARY]
> A notification can do more than say something: be put off until later, carry buttons that act, show a camera snapshot, replace the previous one, clear itself once the problem is gone, be said aloud in the room where you are. Each person can also have their own quiet hours and language.

## Remind me later

Critical notifications and alerts carry a **Later** button on the phone (a critical one waiting has it on the card and in the journal too). The notification leaves the phones and comes back **30 minutes** later to the same people — after the quiet hours if it falls in them; a critical one starts its escalation again. Change the delay in the panel's **Rules** tab (*Reminders and bursts*).

> [!EXAMPLE]
> 22:10, *the dishwasher's salt is low*. You're on the sofa: **Later**. At 22:40 it comes back, while you're in the kitchen.

## Your own buttons

Up to three buttons per notification. Each one runs an action (a script…) or opens a link. The answer is kept in the journal, and the notification disappears from every phone. Buttons that run an action can only come from automations, scripts and administrators.

```yaml
action: notify_hub.send
data:
  message: "Someone is at the gate"
  priority: alert
  actions:
    - title: Open the gate
      action: script.open_gate
    - title: See the camera
      uri: /lovelace/cameras
```

> [!EXAMPLE]
> The parcel delivery rings at the gate while you're upstairs: you tap **Open the gate** on the notification, and the journal shows *Open the gate · Alex*.

## An image or a camera snapshot

`camera: camera.front_door` takes a snapshot when the notification is sent and shows it in the notification, the journal and the card. Or give any picture with `image:`.

> [!NOTE]
> Snapshots stay private: only people signed in to your Home Assistant (and its Companion apps) can open them. They are deleted with the notification when the journal forgets it, and all of them when you remove the integration.

> [!EXAMPLE]
> The doorbell notification shows who is at the door, as it was when they rang.

## Updated, not stacked

Give a `tag`: a new notification with the same tag **replaces** the previous one, on the phones and in the journal.

> [!EXAMPLE]
> The washing machine sends *30 %*, *60 %*, *done*, each with `tag: washing_machine`: one notification on your phone that changes, not three.

## Cleared once the problem is gone

`resolve_when` says when the notification is over. Once the entity is in that state, the notification is **resolved**: cleared from the phones, no more escalation, out of the digest. If it already is when the notification is sent, nothing is sent.

```yaml
action: notify_hub.send
data:
  message: "The garage door is open"
  priority: alert
  resolve_when:
    entity_id: binary_sensor.garage_door
    state: "off"
```

> [!EXAMPLE]
> The garage door alert is on your phone; your partner closes the door: the notification disappears from both phones by itself.

## Bursts summed up

When one source sends more than **10 notifications within 5 minutes**, the next ones of those minutes are not sent one by one: a single summary (*12 more notifications from Frigate*) arrives at the end. Critical ones are never held back. Change the numbers in the **Rules** tab (0 turns it off).

## Voice announcements

Critical notifications can also be **said aloud** on the speakers of the rooms where someone is (not the ones sent to some people only, unless `speak: true`): a speaker announces when its room's presence sensor is on, or, without one, when someone is home. Never during the quiet hours, unless critical. The speakers are set in **Settings → Devices & services → Notify Hub → Configure → Extras**; the voice engine and the priorities announced in the panel's **Routing** tab. `speak: true` or `false` in `notify_hub.send` decides for one notification.

In the same **Routing** section, **Announcement volume** sets the speakers to a volume for the sentence (empty: they keep theirs), and **Put the volume back** returns each one to its own volume afterwards. A speaker that can announce pauses its music and resumes it after the sentence.

> [!EXAMPLE]
> Smoke in the kitchen at night: besides the phones, the kitchen speaker and the hall voice assistant say *Smoke detected in the kitchen*.

## Each person's own quiet hours and language

In the **Routing** tab, open a person's **Channels**:

- **Own quiet hours**, or a **Do not disturb** entity (a phone's focus sensor): their alerts and infos wait until it ends, while the others get them at once;
- **Language**: the buttons and the digest in their language; give `translations` to `notify_hub.send` to translate your message too.

```yaml
translations:
  fr: { title: "Fuite", message: "Fuite sous l’évier" }
```

> [!EXAMPLE]
> Sam works nights and sleeps until 14:00: with his own quiet hours, the laundry info reaches the rest of the family at once, and Sam at 14:00.

## Escalation in steps and who is on call

Instead of *again to everyone, then SMS*, set your own steps in **Configure → Extras**: after how long, to whom, on which channel. A step without people goes to everyone, unless it only has channels (an SMS). A step can go to the person **on call**, read from a calendar whose current event names them.

```yaml
escalation_steps:
  - after: 5
  - after: 5
    on_call: true
  - after: 10
    channels: [notify.sms_gateway]
on_call_calendar: calendar.on_call
```

> [!EXAMPLE]
> A leak at the holiday home: everyone concerned, then after 5 minutes everyone, then whoever is on call this week, then an SMS.

## A different escalation per notification

A server problem should wake only you, a water leak everyone. Name your escalations in **Configure → Extras**, each with its own steps:

```yaml
escalation_policies:
  household:
    - after: 2
    - after: 5
      channels: [notify.sms_gateway]
  server:
    - after: 5
      people: [person.alex]
```

Then pick one with `policy` when you send a critical notification:

```yaml
action: notify_hub.send
data:
  title: "Server"
  message: "The backup server does not answer"
  priority: critical
  people: person.alex
  policy: server
```

Without `policy`, or with a name that doesn't exist, the usual escalation applies. The journal shows the policy followed and its next step.

> [!WARNING]
> The policy only covers what happens while nobody acknowledges. The **first alert** goes to `people`, or to everyone when you leave it out: to wake only Alex, give both `people` and `policy`.

> [!EXAMPLE]
> 03:10, the backup server stops: only Alex's phone rings, then again at 03:15. A leak the same night, with `policy: household`: everyone at once, again after 2 minutes, then an SMS 5 minutes later.

## For your automations

- Events `notify_hub_acknowledged`, `notify_hub_snoozed`, `notify_hub_resolved`, `notify_hub_escalated` and `notify_hub_action`, also offered as **device triggers** of the Notify Hub device.
- The **Away mode** switch, for an automation to turn it on (a holiday calendar, everyone leaving).

> [!EXAMPLE]
> When someone taps **Acknowledge** on the leak alert, an automation turns on the hallway light: the trigger is *Notify Hub — Notification acknowledged*, priority critical.
