"""Constants for Notify Hub."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "notify_hub"
TITLE: Final = "Notify Hub"
VERSION: Final = "1.10.0"

# Priorities, from the most to the least urgent.
PRIORITY_CRITICAL: Final = "critical"
PRIORITY_ALERT: Final = "alert"
PRIORITY_INFO: Final = "info"
PRIORITY_DIGEST: Final = "digest"
PRIORITIES: Final = (PRIORITY_CRITICAL, PRIORITY_ALERT, PRIORITY_INFO, PRIORITY_DIGEST)

# What became of a notification (the journal's `status`).
STATUS_DELIVERED: Final = "delivered"
STATUS_HELD: Final = "held"  # waiting for the end of the quiet hours
STATUS_GROUPED: Final = "grouped"  # in the next digest
STATUS_DUPLICATE: Final = "duplicate"  # same topic too soon: not sent
STATUS_PENDING: Final = "pending"  # critical, waiting to be acknowledged
STATUS_ACKNOWLEDGED: Final = "acknowledged"
STATUS_NOBODY: Final = "nobody"  # no channel to send it to
STATUS_FAILED: Final = "failed"
STATUS_OFFLINE: Final = "offline"  # its phones only take local push and are not connected: sent when they are
STATUS_MUTED: Final = "muted"  # its source is muted: kept in the journal, sent to nobody
STATUS_UNSUBSCRIBED: Final = "unsubscribed"  # everyone it was meant for turned it off in "My notifications"
STATUS_SNOOZED: Final = "snoozed"  # "Remind me later": sent again at `next`
STATUS_RESOLVED: Final = "resolved"  # its `resolve_when` condition came true: cleared from the phones
STATUS_BURST: Final = "burst"  # part of a burst of its source: counted in one summary instead
# The statuses still "open": a resolve_when condition, an action button or "Remind me later" can still act on them.
OPEN_STATUSES: Final = (
    STATUS_DELIVERED,
    STATUS_PENDING,
    STATUS_HELD,
    STATUS_GROUPED,
    STATUS_SNOOZED,
    STATUS_OFFLINE,
)

# Options (entry options, edited in the panel's Rules and Settings tabs or the options flow).
CONF_QUIET_START: Final = "quiet_start"
CONF_QUIET_END: Final = "quiet_end"
CONF_QUIET_ENABLED: Final = "quiet_enabled"
CONF_DEDUP_MINUTES: Final = "dedup_minutes"
CONF_DIGEST_TIMES: Final = "digest_times"
CONF_ESCALATION_MINUTES: Final = "escalation_minutes"
CONF_SMS_SERVICE: Final = "sms_service"
CONF_AWAY_MODE: Final = "away_mode"
CONF_PEOPLE: Final = "people"  # {person entity: [notify services]}: overrides the channels found
# [person entity]: people who are never notified (technical accounts, a wall tablet…), listed apart in the panel.
CONF_NAMED_ONLY: Final = "named_only"
CONF_EXCLUDED_PEOPLE: Final = "excluded_people"
# {person entity: entity}: where a person's presence is read instead of the person's own state (a binary sensor of a
# room presence system such as ESPresence, an input_boolean, a device tracker): `on` or `home` is at home.
CONF_PRESENCE: Final = "presence"
CONF_RETENTION_DAYS: Final = "retention_days"
# {person entity: {"sources": [source keys], "priorities": [priorities]}}: what each person turned off for
# themselves in the panel's "My notifications" tab (any user, admin or not, for the person linked to their account).
# Critical notifications are always received.
CONF_SUBSCRIPTIONS: Final = "subscriptions"
# The priorities a person may turn off (critical ones always come through).
OPTIONAL_PRIORITIES: Final = ("alert", "info", "digest")
# {source key: rule} — name, icon, color, priority, people, ignore_quiet, dedup_minutes, muted (see sources.py).
CONF_SOURCES: Final = "sources"
# The notifications other integrations raise in Home Assistant, sent through the hub too.
CONF_CAPTURE_PERSISTENT: Final = "capture_persistent"  # persistent notifications (the bell of the sidebar)
CONF_CAPTURE_REPAIRS: Final = "capture_repairs"  # new repairs (Settings → Repairs)
# Captured notifications held back: minutes after Home Assistant started during which they wait (a repair raised
# while the integrations load, then gone), a delay for every captured one (sent only if still there), and the rules
# by integration and id (capture.py).
CONF_CAPTURE_GRACE: Final = "capture_grace_minutes"
CONF_CAPTURE_DELAY: Final = "capture_delay_minutes"
CONF_CAPTURE_RULES: Final = "capture_rules"
# "Remind me later": the minutes a snoozed notification waits before it is sent again (its button on the phones,
# the card and the panel); alerts get the button too unless `snooze_alerts` is off.
CONF_SNOOZE_MINUTES: Final = "snooze_minutes"
CONF_SNOOZE_ALERTS: Final = "snooze_alerts"
# Bursts: past `burst_count` notifications of one source within `burst_minutes`, the next ones of that window are
# counted and sent as one summary when it ends (0: off). Critical ones are never held back.
CONF_BURST_COUNT: Final = "burst_count"
CONF_BURST_MINUTES: Final = "burst_minutes"
# Voice announcements: the TTS entity (tts.*), the priorities announced, and the speakers — a list of
# {"speaker": media_player.* or assist_satellite.*, "presence": entity (optional)}: a speaker announces when its
# presence entity is on (someone in that room), or, without one, when someone is home.
CONF_TTS_ENGINE: Final = "tts_engine"
CONF_TTS_PRIORITIES: Final = "tts_priorities"
CONF_SPEAKERS: Final = "speakers"
# The volume (0-100) media players are set to for an announcement (unset: theirs), put back after it unless
# `tts_restore` is off.
CONF_TTS_VOLUME: Final = "tts_volume"
CONF_TTS_RESTORE: Final = "tts_restore"
# Per person: {person: {"start": "HH:MM", "end": "HH:MM"}} quiet hours of their own, and {person: entity} a "do not
# disturb" entity (a phone's focus sensor, an input boolean): on is quiet. Alerts and infos wait for them.
CONF_PERSON_QUIET: Final = "person_quiet"
CONF_DND: Final = "dnd"
# Escalation in steps, instead of `escalation_minutes` + `sms_service` when set: a list of {"after": minutes since
# the previous step, "people": [person] (empty: everyone), "channels": [notify service or entity], "on_call": bool
# (the person named by the current event of `on_call_calendar`)}.
CONF_ESCALATION_STEPS: Final = "escalation_steps"
CONF_ON_CALL_CALENDAR: Final = "on_call_calendar"
# Named escalations, {name: steps as above}: a critical notification sent with that `policy` follows its steps.
CONF_ESCALATION_POLICIES: Final = "escalation_policies"
# {person: language}: the language of what the hub writes for them (buttons, digest, translations given to send),
# else their Home Assistant profile's, else the server's.
CONF_LANGUAGES: Final = "languages"
# The panel's top bar: "off" (shown) or "all" (hidden, the tabs stay with the menu and the buttons).
CONF_HIDE_HEADER: Final = "hide_header"
HIDE_HEADER_MODES: Final = ("off", "all")
# The header on phones: "normal" (90 px) or "tall" (118 px, the scene under the title)
CONF_PHONE_HEADER: Final = "phone_header"
PHONE_HEADERS: Final = ("normal", "tall")

DEFAULT_QUIET_START: Final = "22:00"
DEFAULT_QUIET_END: Final = "07:00"
DEFAULT_DEDUP_MINUTES: Final = 10
DEFAULT_DIGEST_TIMES: Final = ("08:00", "19:00")
# A critical notification goes again to everyone after the first delay, then to the SMS service after the second.
DEFAULT_ESCALATION_MINUTES: Final = (5, 10)
DEFAULT_RETENTION_DAYS: Final = 7
DEFAULT_SNOOZE_MINUTES: Final = 30
DEFAULT_BURST_COUNT: Final = 10
DEFAULT_BURST_MINUTES: Final = 5
DEFAULT_TTS_PRIORITIES: Final = ("critical",)
# The most buttons a notification may carry (the Companion app shows three).
MAX_ACTIONS: Final = 3

# Journal kept in .storage, newest first.
MAX_JOURNAL: Final = 2000
STORAGE_KEY: Final = DOMAIN
STORAGE_VERSION: Final = 1
SAVE_DELAY: Final = 5
TICK: Final = timedelta(seconds=30)

# The action id of the "Acknowledge" button of a critical notification (mobile app actionable notifications).
ACK_ACTION: Final = "NOTIFY_HUB_ACK"
EVENT_ACTION: Final = "mobile_app_notification_action"
SNOOZE_ACTION: Final = "NOTIFY_HUB_SNOOZE"
DO_ACTION: Final = "NOTIFY_HUB_DO"
# Fired for every notification handled, with its journal entry.
EVENT_SENT: Final = f"{DOMAIN}_notification"
# Fired when a notification is acknowledged, snoozed, resolved, escalated, or one of its buttons pressed (also the
# hub device's triggers).
EVENT_KINDS: Final = ("acknowledged", "snoozed", "resolved", "escalated", "action")

SERVICE_SEND: Final = "send"
SERVICE_ACKNOWLEDGE: Final = "acknowledge"
SERVICE_SEND_DIGEST: Final = "send_digest"
SERVICE_SNOOZE: Final = "snooze"
SERVICE_RESOLVE: Final = "resolve"
ATTR_MESSAGE: Final = "message"
ATTR_TITLE: Final = "title"
ATTR_PRIORITY: Final = "priority"
ATTR_TOPIC: Final = "topic"
ATTR_SOURCE: Final = "source"
ATTR_PEOPLE: Final = "people"
ATTR_URL: Final = "url"
ATTR_DATA: Final = "data"
ATTR_ID: Final = "id"
ATTR_ACTIONS: Final = "actions"
ATTR_IMAGE: Final = "image"
ATTR_CAMERA: Final = "camera"
ATTR_TAG: Final = "tag"
ATTR_POLICY: Final = "policy"
ATTR_RESOLVE_WHEN: Final = "resolve_when"
ATTR_SPEAK: Final = "speak"
ATTR_TRANSLATIONS: Final = "translations"
ATTR_MINUTES: Final = "minutes"

PANEL_URL: Final = "notify-hub"
PANEL_ICON: Final = "mdi:bell-ring"
