"""The hub: every notification goes through `NotifyHub.async_send`, which routes, holds, groups or escalates it.

Routing: each person (`person.*`) has channels — the notify services of the mobile apps of their device trackers,
found by themselves, or the ones set in the options (`people`). A person in `excluded_people` is never notified;
whether a person is at home is read from their `presence` entity when one is set (on/home), else from the person.
By priority:
- critical: everyone at once, through the quiet hours, with the critical sound and an "Acknowledge" button; while
  nobody acknowledges, sent again to everyone after the first escalation delay, then to the SMS service after the
  second;
- alert: the people at home (everyone when nobody is home), held until the end of the quiet hours;
- info: the people at home, held during the quiet hours; with nobody home, put in the next digest (or sent to everyone
  in away mode);
- digest: kept for the next digest, sent at the digest times as one message.
A notification whose topic (else title and message) was handled less than `dedup_minutes` ago is not sent again.
Each notification is filed under its source (an integration, found by itself, see sources.py), whose rules — forced
priority, people, duplicate delay, quiet hours ignored, muted (its critical ones still sent) — apply before the above,
while the rule's `conditions` are met (conditions.py); its icon, color, link and Android channel go to the phones and
its icon and color to the panel and the card.
Last, each person's own choices (`subscriptions`, set by them in the panel's "My notifications" tab): the sources and
priorities they turned off are not sent to them — never a critical one. When everyone at home turned it off, it goes
on as when nobody is home (the people away who want it, or the digest); a notification everyone it was meant for
turned off is "unsubscribed"; a digest only lists, for each person, the notifications they still want.
Per person, their own quiet hours or "do not disturb" entity hold back the alerts and infos meant for them (`later`),
sent to them when it ends; what the hub writes for them (buttons, digest, `translations`) is in their language.
Then the extras (features.py): "Remind me later", the buttons given to `send` (`actions`), an image or a camera
snapshot, a `tag` that replaces the previous notification, `resolve_when` (cleared once the condition is true), bursts
of one source summed up, voice announcements, escalation in steps with an on-call calendar, the statistics and each
person's inbox.
A phone without cloud push (the Companion app without Google services) only gets a notification while it is connected to
Home Assistant: someone reachable on such phones only is kept in `offline`, and sent to once one connects (features.py).
Everything is kept in a journal (.storage), newest first, for the panel, the card and the sensors.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable
from datetime import datetime, time, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_HOME, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import CALLBACK_TYPE, Context, Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify
from homeassistant.util.yaml import dump

from .capture import SENDING, Capture
from .conditions import RuleConditions, look_of
from .const import (
    ACK_ACTION,
    ATTR_ACTIONS,
    CONF_AWAY_MODE,
    CONF_DEDUP_MINUTES,
    CONF_DIGEST_TIMES,
    CONF_DND,
    CONF_ESCALATION_MINUTES,
    CONF_EXCLUDED_PEOPLE,
    CONF_LANGUAGES,
    CONF_NAMED_ONLY,
    CONF_PEOPLE,
    CONF_PERSON_QUIET,
    CONF_PRESENCE,
    CONF_QUIET_ENABLED,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_RETENTION_DAYS,
    CONF_SMS_SERVICE,
    CONF_SNOOZE_ALERTS,
    CONF_SOURCES,
    CONF_SUBSCRIPTIONS,
    DEFAULT_DEDUP_MINUTES,
    DEFAULT_DIGEST_TIMES,
    DEFAULT_ESCALATION_MINUTES,
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_START,
    DEFAULT_RETENTION_DAYS,
    DO_ACTION,
    DOMAIN,
    EVENT_ACTION,
    EVENT_SENT,
    MAX_ACTIONS,
    MAX_JOURNAL,
    PRIORITIES,
    PRIORITY_ALERT,
    PRIORITY_CRITICAL,
    PRIORITY_DIGEST,
    PRIORITY_INFO,
    SAVE_DELAY,
    SNOOZE_ACTION,
    STATUS_ACKNOWLEDGED,
    STATUS_BURST,
    STATUS_DELIVERED,
    STATUS_DUPLICATE,
    STATUS_FAILED,
    STATUS_GROUPED,
    STATUS_HELD,
    STATUS_MUTED,
    STATUS_NOBODY,
    STATUS_OFFLINE,
    STATUS_PENDING,
    STATUS_RESOLVED,
    STATUS_SNOOZED,
    STATUS_UNSUBSCRIBED,
    STORAGE_KEY,
    STORAGE_VERSION,
    TICK,
)
from .features import HubFeatures
from .sources import integration_name, is_integration, resolve
from .strings import text

_LOGGER = logging.getLogger(__name__)

SERVICE_SEND_MESSAGE = "send_message"  # notify.send_message: the notify entities' action

# The statuses that count as "handled" for the duplicate check (a failed or duplicate one does not block the next).
_HANDLED = {
    STATUS_DELIVERED,
    STATUS_HELD,
    STATUS_GROUPED,
    STATUS_PENDING,
    STATUS_ACKNOWLEDGED,
    STATUS_SNOOZED,
    STATUS_OFFLINE,
}
# A user's profile language is read again after this long (they may change it).
LANGUAGE_CACHE = timedelta(hours=1)
# Lines listed in a digest message; the rest are counted.
DIGEST_LINES = 8


def parse_time(value: Any, default: str) -> time:
    """`HH:MM` (or `HH:MM:SS`) as a time; the default when it is not one."""
    for candidate in (value, default):
        try:
            parts = [int(p) for p in str(candidate).split(":")[:2]]
            return time(parts[0], parts[1])
        except (ValueError, IndexError):
            continue
    return time(0, 0)


def in_window(now: time, start: time, end: time) -> bool:
    """Whether `now` is in [start, end), the window crossing midnight when it ends before it starts."""
    if start == end:
        return False
    if start < end:
        return start <= now < end
    return now >= start or now < end


class NotifyHub(HubFeatures):
    """Routes, holds, groups, deduplicates and escalates the notifications; keeps their journal."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.journal: list[dict[str, Any]] = []
        self._digest_sent: str | None = None  # "<date> <HH:MM>" of the last digest sent
        self._listeners: list[CALLBACK_TYPE] = []
        self._unsubs: list[Callable[[], None]] = []
        # counts() is read by the five sensors and the summary at every change: computed once per change (and per
        # hour, for the "today" and "7 days" windows) instead of parsing the whole journal six times.
        self._rev = 0
        self._counts: tuple[tuple[int, str], dict[str, int]] | None = None
        self._read: dict[str, str] = {}  # {person: time} each person's inbox read up to
        # {user id: (language of their profile, when it was read)}: read again after LANGUAGE_CACHE.
        self._user_langs: dict[str, tuple[str | None, datetime]] = {}
        self.capture = Capture(self)
        self.rule_conditions = RuleConditions(hass)
        HubFeatures.__init__(self)

    # ── Options ─────────────────────────────────────────────────────────────

    @property
    def options(self) -> dict[str, Any]:
        return dict(self.entry.options)

    @property
    def quiet_hours(self) -> tuple[time, time] | None:
        """(start, end) of the quiet hours, None when they are off."""
        if not self.options.get(CONF_QUIET_ENABLED, True):
            return None
        return (
            parse_time(self.options.get(CONF_QUIET_START), DEFAULT_QUIET_START),
            parse_time(self.options.get(CONF_QUIET_END), DEFAULT_QUIET_END),
        )

    def is_quiet(self, now: datetime | None = None) -> bool:
        window = self.quiet_hours
        local = dt_util.as_local(now or dt_util.utcnow()).time()
        return window is not None and in_window(local, *window)

    @property
    def dedup(self) -> timedelta:
        return timedelta(minutes=float(self.options.get(CONF_DEDUP_MINUTES, DEFAULT_DEDUP_MINUTES)))

    @property
    def digest_times(self) -> list[time]:
        raw = self.options.get(CONF_DIGEST_TIMES, list(DEFAULT_DIGEST_TIMES))
        if isinstance(raw, str):
            raw = [part.strip() for part in raw.split(",") if part.strip()]
        return sorted({parse_time(value, "08:00") for value in raw})

    @property
    def escalation(self) -> tuple[float, float]:
        raw = self.options.get(CONF_ESCALATION_MINUTES, list(DEFAULT_ESCALATION_MINUTES))
        try:
            first, second = float(raw[0]), float(raw[1])
        except (TypeError, ValueError, IndexError):
            first, second = DEFAULT_ESCALATION_MINUTES
        return first, second

    def source_rule(self, key: str) -> dict[str, Any]:
        """The rule set for a source (empty when none)."""
        rules = self.options.get(CONF_SOURCES) or {}
        rule = rules.get(key) if key else None
        return dict(rule) if isinstance(rule, dict) else {}

    def entry_rule(self, entry: dict[str, Any]) -> dict[str, Any]:
        """The rule that applies to a notification already handled: its source's, or only its look when the rule's
        conditions were not met when it was sent."""
        rule = self.source_rule(entry.get("source_key") or "")
        return look_of(rule) if entry.get("rule_off") else rule

    @property
    def sms_service(self) -> str | None:
        return str(self.options.get(CONF_SMS_SERVICE) or "").strip() or None

    # ── People and channels ─────────────────────────────────────────────────

    def people(self) -> list[dict[str, Any]]:
        """Every person: entity, name, at home, channels (the options' ones, else those found), whether set, whether
        excluded and the presence entity set for them."""
        overrides: dict[str, list[str]] = self.options.get(CONF_PEOPLE) or {}
        excluded = set(self.options.get(CONF_EXCLUDED_PEOPLE) or [])
        presence: dict[str, str] = self.options.get(CONF_PRESENCE) or {}
        out = []
        for state in sorted(self.hass.states.async_all("person"), key=lambda s: s.name.lower()):
            set_by_hand = state.entity_id in overrides
            channels = list(overrides[state.entity_id]) if set_by_hand else self._found_channels(state.entity_id)
            sensor = presence.get(state.entity_id)
            out.append(
                {
                    "entity_id": state.entity_id,
                    "name": state.name,
                    "home": self._at_home(state.state, sensor),
                    "channels": channels,
                    "custom": set_by_hand,
                    "excluded": state.entity_id in excluded,
                    "presence": sensor,
                    "picture": state.attributes.get("entity_picture"),
                    "user_id": state.attributes.get("user_id"),
                    "subscription": self.subscription(state.entity_id),
                    "language": (self.options.get(CONF_LANGUAGES) or {}).get(state.entity_id),
                    "dnd": (self.options.get(CONF_DND) or {}).get(state.entity_id),
                    "quiet": (self.options.get(CONF_PERSON_QUIET) or {}).get(state.entity_id),
                }
            )
        return out

    def subscription(self, person: str) -> dict[str, list[str]]:
        """What the person turned off for themselves: source keys and priorities (both empty: everything)."""
        raw = (self.options.get(CONF_SUBSCRIPTIONS) or {}).get(person)
        raw = raw if isinstance(raw, dict) else {}
        return {
            "sources": [str(k) for k in raw.get("sources") or []],
            "priorities": [str(p) for p in raw.get("priorities") or [] if p != PRIORITY_CRITICAL],
        }

    def person_of_user(self, user_id: str | None) -> dict[str, Any] | None:
        """The person linked to a Home Assistant user (the person's `user_id`), None when there is none."""
        if not user_id:
            return None
        return next((p for p in self.people() if p["user_id"] == user_id), None)

    def wants(self, person: dict[str, Any], entry: dict[str, Any]) -> bool:
        """Whether the person still wants this notification: a critical one always; else not when they turned off
        its priority or its source."""
        if entry.get("priority") == PRIORITY_CRITICAL:
            return True
        mine = person.get("subscription") or self.subscription(person["entity_id"])
        if entry.get("priority") in mine["priorities"]:
            return False
        key = self.key_of(entry)
        return not (key and key in mine["sources"])

    def person_is_quiet(self, person: dict[str, Any], now: datetime | None = None) -> bool:
        """The person's own quiet hours, or their "do not disturb" entity on."""
        dnd = self.hass.states.get(person["dnd"]) if person.get("dnd") else None
        if dnd is not None and dnd.state in (STATE_ON, "true", "dnd", "do_not_disturb"):
            return True
        window = person.get("quiet")
        if not isinstance(window, dict) or not window.get("start") or not window.get("end"):
            return False
        local = dt_util.as_local(now or dt_util.utcnow()).time()
        return in_window(local, parse_time(window["start"], "22:00"), parse_time(window["end"], "07:00"))

    async def language_of(self, person: dict[str, Any] | None) -> str:
        """The language of what the hub writes for this person: set for them in the panel, else their profile's,
        else the server's."""
        if person and person.get("language"):
            return str(person["language"])
        user = person.get("user_id") if person else None
        if user:
            cached = self._user_langs.get(user)
            now = dt_util.utcnow()
            if cached is None or now - cached[1] > LANGUAGE_CACHE:
                cached = self._user_langs[user] = (await self._profile_language(user), now)
            if cached[0]:
                return str(cached[0])
        return str(self.hass.config.language or "en")

    async def _profile_language(self, user_id: str) -> str | None:
        """The language a user picked in their Home Assistant profile (frontend user data), None when unset."""
        try:
            from homeassistant.components.frontend.storage import async_user_store  # noqa: PLC0415

            store = await async_user_store(self.hass, user_id)
        except Exception:  # noqa: BLE001 — no frontend (tests), or its storage changed
            return None
        # Older Home Assistant versions return (store, data).
        data = store[1] if isinstance(store, tuple) else getattr(store, "data", None)
        value = (data or {}).get("language")
        if isinstance(value, dict):
            value = value.get("language")
        return str(value) if value else None

    def _at_home(self, person_state: str, sensor: str | None) -> bool:
        """At home: the presence entity's state when set and known (on, home), else the person's state."""
        other = self.hass.states.get(sensor) if sensor else None
        if other is not None and other.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return other.state in (STATE_ON, STATE_HOME)
        return person_state == STATE_HOME

    def _found_channels(self, person: str) -> list[str]:
        """The notify services of the mobile apps whose device tracker belongs to the person."""
        state = self.hass.states.get(person)
        trackers = state.attributes.get("device_trackers", []) if state else []
        entities, devices = er.async_get(self.hass), dr.async_get(self.hass)
        found: list[str] = []
        for tracker in trackers:
            entry = entities.async_get(tracker)
            if entry is None or entry.platform != "mobile_app" or entry.device_id is None:
                continue
            device = devices.async_get(entry.device_id)
            if device is None:
                continue
            # The Companion app names its notify service after the device name it registered with (the device's
            # `name`); a name given in Home Assistant (`name_by_user`) does not rename the service, so it is only
            # tried second (it used to be tried first, and a renamed phone got no notification).
            for name in (device.name, device.name_by_user):
                service = f"mobile_app_{slugify(name or '')}"
                if name and self.hass.services.has_service("notify", service):
                    if f"notify.{service}" not in found:
                        found.append(f"notify.{service}")
                    break
        return found

    def notify_services(self) -> list[str]:
        """Every channel for the panel's pickers: the legacy notify services and the notify entities (Telegram
        bot, …). Not the hub itself (a loop), nor `notify.send_message`, which needs an entity to send to."""
        services = self.hass.services.async_services().get("notify", {})
        legacy = {f"notify.{name}" for name in services if name not in (DOMAIN, SERVICE_SEND_MESSAGE)}
        return sorted(legacy | set(self._notify_entities()))

    def _own_entities(self) -> set[str]:
        """The hub's own notify entities (`notify.notify_hub`, whatever it was renamed to)."""
        entities = er.async_get(self.hass)
        own = {e.entity_id for e in er.async_entries_for_config_entry(entities, self.entry.entry_id)}
        return own | {f"notify.{DOMAIN}"}

    def _notify_entities(self) -> list[str]:
        """The notify entities of the other integrations, sent to with `notify.send_message`."""
        own = self._own_entities()
        return [e for e in self.hass.states.async_entity_ids("notify") if e not in own]

    def _targets(self, names: list[str] | None, *, present_only: bool) -> list[dict[str, Any]]:
        """The people to notify: those named (entity or name), else those at home (`present_only`), else everyone."""
        people = [p for p in self.people() if p["channels"] and not p["excluded"]]
        if names:
            wanted = {n.lower() for n in names}
            return [p for p in people if p["entity_id"].lower() in wanted or p["name"].lower() in wanted]
        named_only = set(self.options.get(CONF_NAMED_ONLY) or [])
        people = [p for p in people if p["entity_id"] not in named_only]
        if present_only:
            return [p for p in people if p["home"]]
        return people

    # ── Lifecycle ───────────────────────────────────────────────────────────

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        journal = data.get("journal")
        self.journal = [e for e in journal if isinstance(e, dict) and e.get("id")] if isinstance(journal, list) else []
        self._digest_sent = data.get("digest_sent")
        read = data.get("read")
        self._read = {str(k): str(v) for k, v in read.items()} if isinstance(read, dict) else {}
        if self._digest_sent is None:
            # A first start sends no digest for a time already passed today.
            self._digest_sent = self._last_digest_slot(dt_util.now())
        self._unsubs.append(async_track_time_interval(self.hass, self._async_tick, TICK))
        self._unsubs.append(self.hass.bus.async_listen(EVENT_ACTION, self._async_on_action))
        self.capture.async_sync()
        self._prepare_conditions()
        self.features_load()

    def _prepare_conditions(self) -> None:
        """The sources' conditions checked ahead, for the captured notifications' delay (capture.py)."""
        self.hass.async_create_task(
            self.rule_conditions.async_prepare(self.options.get(CONF_SOURCES) or {}), "notify_hub conditions"
        )

    @callback
    def async_options_updated(self) -> None:
        """The options changed: the captures follow them, the entities and the panel show them."""
        self.capture.async_sync()
        self._user_langs.clear()
        self.rule_conditions.clear()
        self._prepare_conditions()
        self._changed()

    async def async_unload(self) -> None:
        self.capture.async_stop()
        self.features_unload()
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        await self._store.async_save(self._data())

    def _data(self) -> dict[str, Any]:
        return {"journal": self.journal[:MAX_JOURNAL], "digest_sent": self._digest_sent, "read": self._read}

    def _changed(self) -> None:
        self._rev += 1
        self.features_changed()
        self._store.async_delay_save(self._data, SAVE_DELAY)
        for listener in list(self._listeners):
            listener()

    @callback
    def async_add_listener(self, update: CALLBACK_TYPE) -> Callable[[], None]:
        self._listeners.append(update)
        return lambda: self._listeners.remove(update)

    # ── Sending ─────────────────────────────────────────────────────────────

    async def async_send(
        self,
        message: str,
        *,
        title: str | None = None,
        priority: str = PRIORITY_INFO,
        topic: str | None = None,
        source: str | None = None,
        people: list[str] | None = None,
        url: str | None = None,
        data: dict[str, Any] | None = None,
        context: Context | None = None,
        found: dict[str, Any] | None = None,
        journal_only: bool = False,
        actions: list[dict[str, Any]] | None = None,
        image: str | None = None,
        camera: str | None = None,
        tag: str | None = None,
        resolve_when: dict[str, Any] | str | None = None,
        speak: bool | None = None,
        translations: dict[str, dict[str, str]] | None = None,
        summary: bool = False,
        policy: Any = None,
    ) -> dict[str, Any]:
        """Handle one notification; its journal entry (with its `status`) is returned.

        The source is resolved from `source` (else the caller found from `context`), unless `found` gives it already
        (a captured notification); its rule may force the priority and the people. `journal_only` (a capture rule):
        kept in the journal and sent to nobody, like a muted source. The extras (buttons, image, tag, resolve_when,
        voice, translations, policy): see features.py; `summary` marks a burst's summary (never counted in a burst)."""
        now = dt_util.utcnow()
        src = found or resolve(self.hass, source, context)
        rule = self.source_rule(src["key"])
        # The rule's conditions (conditions.py): not met, only its look applies.
        rule_off = not await self.rule_conditions.async_met(
            src["key"],
            rule,
            {
                "title": title,
                "message": message,
                "priority": priority,
                "source": rule.get("name") or src["name"],
                "topic": topic,
            },
        )
        if rule_off:
            rule = look_of(rule)
        if rule.get("priority") in PRIORITIES:
            priority = rule["priority"]
        if not people and rule.get("people"):
            people = list(rule["people"])
        entry: dict[str, Any] = {
            "id": uuid.uuid4().hex[:12],
            "time": now.isoformat(),
            "title": title or "",
            "message": message,
            "priority": priority,
            "topic": topic or f"{title or ''}|{message}",
            "source": rule.get("name") or src["name"],
            "source_key": src["key"],
            "domain": src.get("domain"),
            "origin": src.get("origin"),
            "url": url,
            "data": data or {},
            "requested": list(people or []),
            "people": [],
            "people_ids": [],
            "status": STATUS_DELIVERED,
        }
        if rule_off:
            entry["rule_off"] = True
        if not url and rule.get("url"):
            entry["url"] = rule["url"]
        self.add_extras(
            entry,
            actions=actions,
            tag=tag,
            resolve_when=resolve_when,
            speak=speak,
            translations=translations,
            summary=summary,
            policy=policy,
        )
        if image or camera:
            entry["image"] = await self.async_image(entry["id"], image, camera)
        dedup = self.dedup
        if isinstance(rule.get("dedup_minutes"), int | float):
            dedup = timedelta(minutes=float(rule["dedup_minutes"]))
        # A muted source is kept quiet, but never its critical notifications (a leak, smoke…).
        if (rule.get("muted") or journal_only) and priority != PRIORITY_CRITICAL:
            entry["status"] = STATUS_MUTED
        elif self.resolved_already(entry):
            # Already true (the door closed meanwhile): nothing to say.
            entry["status"] = STATUS_RESOLVED
        elif self._duplicate(entry, now, dedup):
            entry["status"] = STATUS_DUPLICATE
        elif self.in_burst(entry, now):
            entry["status"] = STATUS_BURST
        elif priority == PRIORITY_DIGEST:
            entry["status"] = STATUS_GROUPED
        elif priority == PRIORITY_CRITICAL:
            await self._send_critical(entry, people)
        elif self.is_quiet(now) and not rule.get("ignore_quiet"):
            entry["status"] = STATUS_HELD
        else:
            await self._send_normal(entry, people)
        if entry.get("tag") and entry["status"] not in (STATUS_DUPLICATE, STATUS_MUTED, STATUS_RESOLVED):
            self.replace_tagged(entry)
        self._record(entry)
        return entry

    def _duplicate(self, entry: dict[str, Any], now: datetime, dedup: timedelta) -> bool:
        since = now - dedup
        for past in self.journal:
            if dt_util.parse_datetime(past["time"]) < since:
                break
            if sorted(past.get("requested") or []) != sorted(entry.get("requested") or []):
                continue
            if past["topic"] == entry["topic"] and past["status"] in _HANDLED:
                return True
        return False

    async def _send_normal(self, entry: dict[str, Any], people: list[str] | None) -> None:
        """An alert or an info: the people at home who want it (or the ones named); with nobody home — or nobody at
        home who wants it — see the module doc."""
        targets = self._targets(people, present_only=True)
        if not people:
            everyone = self._targets(None, present_only=False)
            if everyone and not any(self.wants(p, entry) for p in everyone):
                entry["status"] = STATUS_UNSUBSCRIBED
                return
            targets = [p for p in targets if self.wants(p, entry)]
        if not targets and not people:
            if entry["priority"] == PRIORITY_INFO and not self.options.get(CONF_AWAY_MODE, False):
                entry["status"] = STATUS_GROUPED
                return
            targets = self._targets(None, present_only=False)
        await self._deliver(entry, targets)

    async def _send_critical(self, entry: dict[str, Any], people: list[str] | None) -> None:
        targets = self._targets(people, present_only=False)
        # In the journal before it goes out: the first person reached can acknowledge it while the others are sent to.
        entry["status"] = STATUS_PENDING
        self.journal.insert(0, entry)
        status = await self.send_pending(entry, targets)
        # Nobody reached because the phones are not connected: the escalation (the SMS) matters all the more.
        if status in (STATUS_DELIVERED, STATUS_OFFLINE):
            entry["stage"] = 0
            entry["next"] = (dt_util.utcnow() + timedelta(minutes=self.first_escalation(entry))).isoformat()
        elif status:
            entry["status"] = status

    async def _deliver(
        self, entry: dict[str, Any], targets: list[dict[str, Any]], *, critical: bool = False, chosen: bool = False
    ) -> None:
        """Send to every channel of the targets who still want it (`chosen`: already sorted out, a digest); the status
        says whether anyone got it."""
        if not targets:
            entry["status"] = STATUS_NOBODY
            return
        if not chosen:
            targets = [p for p in targets if self.wants(p, entry)]
        if not targets:
            entry["status"] = STATUS_UNSUBSCRIBED
            return
        later: list[str] = []
        if not critical and not chosen and entry.get("priority") in (PRIORITY_ALERT, PRIORITY_INFO):
            # The people in their own quiet hours (or "do not disturb") get it when they end.
            rule = self.entry_rule(entry)
            if not rule.get("ignore_quiet"):
                later = [p["entity_id"] for p in targets if self.person_is_quiet(p)]
                targets = [p for p in targets if p["entity_id"] not in later]
        reached: list[str] = []
        ids: list[str] = []
        offline: list[str] = []
        for person in targets:
            ok = False
            lang = await self.language_of(person)
            for channel in person["channels"]:
                ok = await self._call(channel, entry, critical=critical, lang=lang) or ok
            if ok:
                reached.append(person["name"])
                ids.append(person["entity_id"])
            elif self._offline.intersection(person["channels"]):
                offline.append(person["entity_id"])
        entry["people"] = sorted(set(entry["people"]) | set(reached))
        entry["people_ids"] = sorted(set(entry.get("people_ids") or []) | set(ids))
        if later:
            entry["later"] = sorted(set(entry.get("later") or []) | set(later))
        if waiting := sorted((set(entry.get("offline") or []) | set(offline)) - set(ids)):
            entry["offline"] = waiting
        else:
            entry.pop("offline", None)
        if reached:
            entry["status"] = STATUS_DELIVERED
            await self.async_announce(entry)
        elif later:
            entry["status"] = STATUS_HELD
        else:
            entry["status"] = STATUS_OFFLINE if offline else STATUS_FAILED

    async def _call(self, channel: str, entry: dict[str, Any], *, critical: bool, lang: str | None = None) -> bool:
        domain, _, service = channel.partition(".")
        title, message = self.localized(entry, lang)
        payload: dict[str, Any] = {"message": message}
        if title:
            payload["title"] = title
        legacy = service not in (DOMAIN, SERVICE_SEND_MESSAGE) and self.hass.services.has_service(domain, service)
        if domain == "notify" and legacy:
            payload["data"] = self._mobile_data(
                entry, critical=critical, mobile=service.startswith("mobile_app_"), lang=lang
            )
        elif domain == "notify" and channel not in self._own_entities() and self.hass.states.get(channel) is not None:
            # A notify entity: `notify.send_message` takes a message and a title, no `data`.
            payload["entity_id"] = channel
            service = SERVICE_SEND_MESSAGE
        else:
            _LOGGER.warning("Notify Hub: %s is not a notify service or entity", channel)
            return False
        token = SENDING.set(True)
        try:
            await self.hass.services.async_call(domain, service, payload, blocking=True)
        except Exception as err:  # noqa: BLE001 — one channel failing must not stop the others
            if self.not_connected(service, err):
                if channel not in self._offline:
                    _LOGGER.warning(
                        "Notify Hub: the phone of %s is not connected to Home Assistant and has no cloud push; "
                        "its notifications wait until it connects",
                        channel,
                    )
                self._offline.add(channel)
            else:
                self._offline.discard(channel)
                _LOGGER.exception("Notify Hub could not send through %s", channel)
            return False
        finally:
            SENDING.reset(token)
        self._offline.discard(channel)
        return True

    def _mobile_data(
        self, entry: dict[str, Any], *, critical: bool, mobile: bool, lang: str | None = None
    ) -> dict[str, Any]:
        """The notification's `data`: the caller's, plus for the mobile apps a tag (replaces the same notification:
        the one given, else its id), a group, the link, the image, and the buttons — for a critical one the critical
        sound and Acknowledge, then the buttons given to send, then "Remind me later" (critical and alert)."""
        data = dict(entry.get("data") or {})
        if not mobile:
            return data
        data.setdefault("tag", entry.get("tag") or entry["id"])
        if entry["source"]:
            data.setdefault("group", entry["source"])
        # The source's look (Android: the small icon and the accent of the notification).
        rule = self.entry_rule(entry)
        if str(rule.get("icon") or "").startswith("mdi:"):
            data.setdefault("notification_icon", rule["icon"])
        if rule.get("color"):
            data.setdefault("color", rule["color"])
        if entry.get("url"):
            data.setdefault("url", entry["url"])
            data.setdefault("clickAction", entry["url"])
        # The source's Android channel (its sound and importance are set on the phone); a critical one keeps
        # `alarm_stream` below.
        if rule.get("channel") and not critical:
            data.setdefault("channel", rule["channel"])
        if entry.get("image"):
            data.setdefault("image", entry["image"])
        if critical:
            # The critical sound, also when the caller gave other `push` keys (a badge, a category).
            push = dict(data["push"]) if isinstance(data.get("push"), dict) else {}
            push.setdefault("sound", {"name": "default", "critical": 1, "volume": 1.0})
            push.setdefault("interruption-level", "critical")
            data["push"] = push
            data.setdefault("ttl", 0)
            data.setdefault("priority", "high")
            data.setdefault("channel", "alarm_stream")
        if "actions" not in data:
            buttons: list[dict[str, Any]] = []
            if critical:
                buttons.append({"action": f"{ACK_ACTION}_{entry['id']}", "title": text(self.hass, "acknowledge", lang)})
            for index, button in enumerate(entry.get(ATTR_ACTIONS) or []):
                if button.get("uri"):
                    buttons.append({"action": "URI", "title": button["title"], "uri": button["uri"]})
                else:
                    buttons.append({"action": f"{DO_ACTION}_{entry['id']}_{index}", "title": button["title"]})
            snooze = critical or (
                entry.get("priority") == PRIORITY_ALERT and self.options.get(CONF_SNOOZE_ALERTS, True)
            )
            if snooze and len(buttons) < MAX_ACTIONS:
                buttons.append(
                    {
                        "action": f"{SNOOZE_ACTION}_{entry['id']}",
                        "title": text(self.hass, "snooze", lang, n=self.snooze_minutes),
                    }
                )
            if buttons:
                data["actions"] = buttons[:MAX_ACTIONS]
        return data

    def _record(self, entry: dict[str, Any]) -> None:
        if not any(e is entry for e in self.journal):  # a critical one is there already
            self.journal.insert(0, entry)
        self.forget_images(self.journal[MAX_JOURNAL:])
        del self.journal[MAX_JOURNAL:]
        self.hass.bus.async_fire(EVENT_SENT, {k: v for k, v in entry.items() if k != "data"})
        self._changed()

    # ── Acknowledgement ─────────────────────────────────────────────────────

    async def async_acknowledge(self, entry_id: str | None = None, by: str | None = None) -> int:
        """Acknowledge one critical notification (or every pending one): no more escalation, cleared on the
        phones. The number acknowledged."""
        done = 0
        for entry in self.journal:
            critical_snoozed = entry["status"] == STATUS_SNOOZED and entry.get("priority") == PRIORITY_CRITICAL
            if (entry["status"] != STATUS_PENDING and not critical_snoozed) or (entry_id and entry["id"] != entry_id):
                continue
            entry["status"] = STATUS_ACKNOWLEDGED
            entry["acknowledged"] = dt_util.utcnow().isoformat()
            entry["acknowledged_by"] = by
            entry.pop("next", None)
            done += 1
            await self._clear(entry)
            self.fire("acknowledged", entry, by=by)
        if done:
            self._changed()
        return done

    async def _clear(self, entry: dict[str, Any]) -> None:
        """Remove an acknowledged notification from the phones it went to."""
        for person in self.people():
            for channel in person["channels"]:
                domain, _, service = channel.partition(".")
                if not service.startswith("mobile_app_") or not self.hass.services.has_service(domain, service):
                    continue
                try:
                    await self.hass.services.async_call(
                        domain,
                        service,
                        {"message": "clear_notification", "data": {"tag": entry.get("tag") or entry["id"]}},
                        blocking=False,
                    )
                except Exception:  # noqa: BLE001
                    _LOGGER.debug("Could not clear %s on %s", entry["id"], channel)

    async def _async_on_action(self, event: Event) -> None:
        action = str(event.data.get("action") or "")
        if not action.startswith(("NOTIFY_HUB_",)):
            return
        user = event.context.user_id
        name = None
        if user and (found := await self.hass.auth.async_get_user(user)):
            name = found.name
        if action.startswith(f"{ACK_ACTION}_"):
            await self.async_acknowledge(action.removeprefix(f"{ACK_ACTION}_"), name)
        elif action.startswith(f"{SNOOZE_ACTION}_"):
            await self.async_snooze(action.removeprefix(f"{SNOOZE_ACTION}_"), None, name)
        elif action.startswith(f"{DO_ACTION}_"):
            entry_id, _, index = action.removeprefix(f"{DO_ACTION}_").rpartition("_")
            if index.isdigit():
                await self.async_press(entry_id, int(index), name, event.context)

    # ── The tick: quiet hours over, digests, escalation, retention ──────────

    async def _async_tick(self, now: datetime | None = None) -> None:
        now = now or dt_util.utcnow()
        changed = False
        if not self.is_quiet(now):
            changed = await self._release_held() or changed
        slot = self._last_digest_slot(dt_util.as_local(now))
        if slot and slot != self._digest_sent:
            self._digest_sent = slot
            await self.async_send_digest()
            changed = True
        changed = await self._escalate(now) or changed
        changed = await self.features_tick(now) or changed
        changed = self._prune(now) or changed
        if changed:
            self._changed()

    async def _release_held(self) -> bool:
        # Not the ones held for some people only (their own quiet hours): features_tick sends those.
        held = [e for e in reversed(self.journal) if e["status"] == STATUS_HELD and not e.get("later")]
        for entry in held:
            entry["released"] = dt_util.utcnow().isoformat()
            await self._send_normal(entry, entry.get("requested") or None)
        return bool(held)

    def _last_digest_slot(self, local: datetime) -> str | None:
        """The digest time of today already passed, as "<date> <HH:MM>", None before the first one."""
        passed = [t for t in self.digest_times if t <= local.time()]
        return f"{local.date().isoformat()} {passed[-1].strftime('%H:%M')}" if passed else None

    async def async_send_digest(self) -> int:
        """Send what waits for the digest as one message (everyone at home, else everyone); the number sent (0 when
        nobody could be reached: they wait for the next digest)."""
        waiting = [e for e in reversed(self.journal) if e["status"] == STATUS_GROUPED]
        if not waiting:
            return 0
        # Resolve each entry separately. Explicit recipients may be away or opted out of broadcasts.
        broadcast = self._targets(None, present_only=True) or self._targets(None, present_only=False)
        recipients = {}
        wanted: set[str] = set()
        reached: dict[str, list[str]] = {}
        for entry in waiting:
            names = entry.get("requested")
            targets = self._targets(names, present_only=False) if names else broadcast
            if not targets:
                wanted.add(entry["id"])  # Keep queued until an eligible channel is reachable.
            for person in targets:
                if self.wants(person, entry):
                    recipients.setdefault(person["entity_id"], (person, []))[1].append(entry)
        for person, mine in recipients.values():
            if not mine:
                continue
            wanted.update(e["id"] for e in mine)
            digest = self._digest(mine, await self.language_of(person))
            await self._deliver(digest, [person], chosen=True)
            if digest["status"] == STATUS_DELIVERED:
                for entry in mine:
                    reached.setdefault(entry["id"], []).append(person["name"])
                    entry["people_ids"] = sorted({*(entry.get("people_ids") or []), person["entity_id"]})
        if wanted and not reached:
            # Nobody reachable (no channel, or every channel failed): the notifications stay queued for the next
            # digest instead of being lost as "nobody".
            _LOGGER.warning(
                "Notify Hub: nobody reachable for the digest, %s notifications kept for the next one", len(waiting)
            )
            return 0
        now = dt_util.utcnow().isoformat()
        for entry in waiting:
            if entry["id"] in reached:
                entry.update(status=STATUS_DELIVERED, people=sorted(reached[entry["id"]]), digest=now)
            elif entry["id"] not in wanted:
                # Everyone turned it off.
                entry.update(status=STATUS_UNSUBSCRIBED, people=[], digest=now)
            # Wanted, but nobody who wants it could be reached: it waits for the next digest.
        self._changed()
        return sum(1 for e in waiting if e["id"] in reached)

    def _digest(self, entries: list[dict[str, Any]], lang: str | None = None) -> dict[str, Any]:
        """One digest message listing these notifications (the first DIGEST_LINES, the rest counted), in `lang`."""
        lines = []
        for e in entries:
            title, message = self.localized(e, lang)
            lines.append(f"• {title} — {message}" if title else f"• {message}")
        more = len(lines) - DIGEST_LINES
        message = "\n".join(lines[:DIGEST_LINES]) + (f"\n{text(self.hass, 'more', lang, n=more)}" if more > 0 else "")
        return {
            "id": uuid.uuid4().hex[:12],
            "title": text(self.hass, "digest", lang, n=len(entries)),
            "message": message,
            "priority": PRIORITY_DIGEST,
            "source": "",
            "people": [],
            "data": {},
        }

    async def _escalate(self, now: datetime) -> bool:
        due = self.due_pending(now)
        for entry in due:
            # Acknowledged, snoozed or resolved while the previous one was sent.
            if entry["status"] != STATUS_PENDING:
                continue
            if steps := self.escalation_steps(entry):
                await self.escalate_step(entry, steps, now)
            else:
                await self._escalate_twice(entry, now)
        return bool(due)

    async def send_pending(
        self, entry: dict[str, Any], targets: list[dict[str, Any]], *, chosen: bool = False
    ) -> str | None:
        """Send a pending critical notification, or send it again: the delivery's status, None when it was
        acknowledged, snoozed or resolved meanwhile (it stays so, and leaves the phones it just reached)."""
        sent = dict(entry)
        await self._deliver(sent, targets, critical=True, chosen=chosen)
        for key in ("people", "people_ids", "offline", "spoken"):
            if key in sent:
                entry[key] = sent[key]
            else:
                entry.pop(key, None)
        if entry["status"] == STATUS_PENDING:
            return sent["status"]
        # Replaced by a newer one with its tag: that one stays on the phones.
        if not entry.get("replaced_by"):
            await self._clear(entry)
        return None

    async def _escalate_twice(self, entry: dict[str, Any], now: datetime) -> None:
        """Without steps: again to everyone, then the SMS service."""
        first, second = self.escalation
        stage = int(entry.get("stage", 0)) + 1
        entry["stage"] = stage
        if stage == 1:
            if await self.send_pending(entry, self._targets(None, present_only=False)) is None:
                return
            entry["next"] = (now + timedelta(minutes=max(second - first, 0))).isoformat()
        else:
            entry.pop("next", None)
            if self.sms_service:
                await self._call(self.sms_service, {**entry, "data": {}}, critical=False)
                entry["sms"] = True
        self.fire("escalated", entry, stage=stage)

    def _prune(self, now: datetime) -> bool:
        days = float(self.options.get(CONF_RETENTION_DAYS, DEFAULT_RETENTION_DAYS))
        limit = now - timedelta(days=days)
        keep = [
            e
            for e in self.journal
            if dt_util.parse_datetime(e["time"]) >= limit
            or e["status"] in (STATUS_PENDING, STATUS_HELD, STATUS_GROUPED, STATUS_SNOOZED)
        ]
        if len(keep) == len(self.journal):
            return False
        kept = {e["id"] for e in keep}
        self.forget_images([e for e in self.journal if e["id"] not in kept])
        self.journal = keep
        return True

    # ── Figures (sensors, card, panel) ──────────────────────────────────────

    def counts(self) -> dict[str, int]:
        key = (self._rev, dt_util.now().strftime("%Y-%m-%d %H"))
        if self._counts is not None and self._counts[0] == key:
            return dict(self._counts[1])
        result = self._count()
        self._counts = (key, result)
        return dict(result)

    def _count(self) -> dict[str, int]:
        today = dt_util.start_of_local_day()
        week = dt_util.utcnow() - timedelta(days=7)
        sent = grouped = duplicates = pending = held = 0
        for entry in self.journal:
            when = dt_util.parse_datetime(entry["time"])
            status = entry["status"]
            went = status in (STATUS_DELIVERED, STATUS_PENDING, STATUS_ACKNOWLEDGED, STATUS_SNOOZED) or (
                status == STATUS_RESOLVED and entry.get("people")
            )
            if went and when >= today:
                sent += 1
            if status == STATUS_GROUPED:
                grouped += 1
            if status == STATUS_HELD:
                held += 1
            if status == STATUS_PENDING:
                pending += 1
            if status == STATUS_DUPLICATE and when >= week:
                duplicates += 1
        return {"sent_today": sent, "grouped": grouped, "held": held, "duplicates": duplicates, "pending": pending}

    def next_digest(self) -> str | None:
        """Local time (HH:MM) of the next digest time (None without any digest time)."""
        times = self.digest_times
        if not times:
            return None
        local = dt_util.now().time()
        upcoming = [t for t in times if t > local] or times
        return upcoming[0].strftime("%H:%M")

    @staticmethod
    def key_of(entry: dict[str, Any]) -> str:
        """The source key of a journal entry (older entries only have the source's text)."""
        if "source_key" in entry:
            return str(entry["source_key"] or "")
        return slugify(entry.get("source") or "")

    def look(self, entries: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
        """{source key: name, domain, icon, color} of the sources of these entries, for the card and the panel."""
        out: dict[str, dict[str, Any]] = {}
        for entry in entries:
            key = self.key_of(entry)
            if not key or key in out:
                continue
            rule = self.source_rule(key)
            out[key] = {
                "name": rule.get("name") or entry.get("source") or key,
                "domain": entry.get("domain"),
                "icon": rule.get("icon"),
                "color": rule.get("color"),
            }
        return out

    def sources(self) -> list[dict[str, Any]]:
        """Every source seen in the journal or given a rule: its look, its rule, its counts (7 days) and the last
        notification, the busiest first."""
        week = dt_util.utcnow() - timedelta(days=7)
        seen: dict[str, dict[str, Any]] = {}
        for entry in self.journal:  # newest first: the first one met is the last notification
            key = self.key_of(entry)
            if not key:
                continue
            item = seen.setdefault(
                key,
                {
                    "key": key,
                    "name": entry.get("source") or key,
                    "domain": entry.get("domain"),
                    "origins": [],
                    "count": 0,
                    "muted": 0,
                    "last": entry["time"],
                },
            )
            if dt_util.parse_datetime(entry["time"]) >= week:
                item["count"] += 1
                item["muted"] += entry["status"] == STATUS_MUTED
            if (origin := entry.get("origin")) and origin not in item["origins"] and len(item["origins"]) < 5:
                item["origins"].append(origin)
        for key, rule in (self.options.get(CONF_SOURCES) or {}).items():
            if key not in seen:
                # Set ahead of its first notification: an integration shows its name and logo already.
                domain = key if is_integration(self.hass, key) else None
                name = integration_name(self.hass, key) if domain else key
                seen[key] = {
                    "key": key,
                    "name": name,
                    "domain": domain,
                    "origins": [],
                    "count": 0,
                    "muted": 0,
                    "last": None,
                }
            item = seen[key]
            if isinstance(rule, dict):
                item["rule"] = rule
                item["name"] = rule.get("name") or item["name"]
                if rule.get("conditions"):
                    # The panel's editor shows them as YAML.
                    item["conditions_yaml"] = dump(rule["conditions"]).strip()
        for item in seen.values():
            item.setdefault("rule", {})
        return sorted(seen.values(), key=lambda i: (-i["count"], str(i["name"]).lower()))

    def summary(self, limit: int = 20) -> dict[str, Any]:
        """What the card and the panel show."""
        quiet = self.quiet_hours
        recent = self.journal[:limit]
        return {
            "counts": self.counts(),
            "quiet": self.is_quiet(),
            "quiet_hours": [t.strftime("%H:%M") for t in quiet] if quiet else None,
            "next_digest": self.next_digest(),
            "recent": [{**{k: v for k, v in e.items() if k != "data"}, "source_key": self.key_of(e)} for e in recent],
            "sources": self.look(recent),
        }
