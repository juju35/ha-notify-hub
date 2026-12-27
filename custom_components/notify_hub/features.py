"""The hub's extras, mixed into NotifyHub (hub.py):

- "Remind me later" (`async_snooze`): a button on the critical notifications and the alerts (phones, card, panel); the
  notification leaves the phones and comes back after `snooze_minutes` to the same people — a critical one starts
  its escalation again;
- buttons given to `send` (`actions`): `title` and `action` (an action such as `script.open_gate`, with its `data`) or
  `uri` (a link opened on the phone); pressed on a phone or in the panel, the action runs, the answer is kept in the
  journal, the notification is cleared everywhere (a critical one acknowledged);
- an image (`image`, a URL) or a camera snapshot taken when it is sent (`camera`, kept privately: images.py);
- `tag`: a new notification with the same tag replaces the previous one on the phones and in the journal;
- `resolve_when` (`{entity_id, state}`): once the entity is in that state, the notification is resolved — cleared
  from the phones, no more escalation, out of the digest — and not sent at all when it already is;
- bursts: past `burst_count` notifications of one source within `burst_minutes`, the next ones of that window are
  counted and sent as one summary when it ends (never a critical one);
- voice announcements (`tts_engine`, `tts_priorities`, `speakers`): on the speakers of the rooms where someone is, at
  the announcement volume (`tts_volume`) and back to each player's own volume after (`tts_restore`);
- escalation in steps (`escalation_steps`), with an on-call calendar, and named escalations (`escalation_policies`),
  picked with `policy` for one critical notification;
- per person, the alerts and infos held for their own quiet hours (`later`);
- per person, the notifications their phone could not get while it was not connected (`offline`);
- events for the automations and the hub device's triggers: acknowledged, snoozed, resolved, escalated, action;
- the statistics (panel's Statistics tab) and each person's inbox (read / unread, "My notifications").
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.const import STATE_HOME, STATE_ON
from homeassistant.core import CALLBACK_TYPE, Context, Event, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from .const import (
    CONF_BURST_COUNT,
    CONF_BURST_MINUTES,
    CONF_ESCALATION_POLICIES,
    CONF_ESCALATION_STEPS,
    CONF_ON_CALL_CALENDAR,
    CONF_SNOOZE_MINUTES,
    CONF_SPEAKERS,
    CONF_TTS_ENGINE,
    CONF_TTS_PRIORITIES,
    CONF_TTS_RESTORE,
    CONF_TTS_VOLUME,
    DEFAULT_BURST_COUNT,
    DEFAULT_BURST_MINUTES,
    DEFAULT_SNOOZE_MINUTES,
    DEFAULT_TTS_PRIORITIES,
    DOMAIN,
    MAX_ACTIONS,
    OPEN_STATUSES,
    PRIORITIES,
    PRIORITY_CRITICAL,
    STATUS_ACKNOWLEDGED,
    STATUS_BURST,
    STATUS_DELIVERED,
    STATUS_DUPLICATE,
    STATUS_FAILED,
    STATUS_GROUPED,
    STATUS_HELD,
    STATUS_MUTED,
    STATUS_OFFLINE,
    STATUS_PENDING,
    STATUS_RESOLVED,
    STATUS_SNOOZED,
)
from .images import camera_picture, image_folder, image_path, image_url, is_snapshot
from .strings import text

if TYPE_CHECKING:
    from .hub import NotifyHub

_LOGGER = logging.getLogger(__name__)

# A notification waits this long for a phone that is not connected, while its status is one of these.
OFFLINE_FOR = timedelta(hours=24)
# The error of a phone's notify entity then (mobile_app).
NOT_CONNECTED = "device_not_connected_for_local_push_notifications"
_WAITING = {STATUS_OFFLINE, STATUS_DELIVERED, STATUS_PENDING, STATUS_HELD}
# The statuses that count in a burst (what actually went, or would have gone, out).
_COUNTED = {
    STATUS_DELIVERED,
    STATUS_PENDING,
    STATUS_HELD,
    STATUS_GROUPED,
    STATUS_ACKNOWLEDGED,
    STATUS_SNOOZED,
    STATUS_OFFLINE,
}
# A resolve_when condition is followed this long; older notifications are left as they are.
RESOLVE_FOR = timedelta(hours=24)
# A source sending at least this many alerts and infos a day (on average) is suggested for the digest.
NOISY_PER_DAY = 3
# The snapshots folder is swept of the files no journal entry points to: at startup, then this often; a file younger
# than SWEEP_GRACE is kept (its notification may still be on its way to the journal).
SWEEP_EVERY = timedelta(hours=6)
SWEEP_GRACE = timedelta(hours=1)
# The inbox lists this many notifications.
INBOX_SIZE = 50
_ON = {STATE_ON, STATE_HOME, "true", "open", "occupied", "detected"}
# Media players that can announce (MediaPlayerEntityFeature.MEDIA_ANNOUNCE): they pause and resume by themselves.
MEDIA_ANNOUNCE = 1048576
# An announcement's length, to put a player's volume back after it: a start, then about 2.5 words a second; a player
# still playing then is looked at every SPEAK_POLL seconds.
SPEAK_START = 2.0
WORDS_PER_SECOND = 2.5
SPEAK_POLL = 0.5


STEP_SCHEMA = vol.Schema(
    {
        vol.Required("after"): vol.All(vol.Coerce(float), vol.Range(min=0, max=1440)),
        vol.Optional("people"): [cv.string],
        vol.Optional("channels"): [cv.string],
        vol.Optional("on_call"): cv.boolean,
    }
)
STEPS_SCHEMA = vol.All(cv.ensure_list, [STEP_SCHEMA], vol.Length(max=10))
POLICY_NAME = vol.All(cv.string, vol.Strip, vol.Length(min=1, max=50))
POLICIES_SCHEMA = vol.All({POLICY_NAME: vol.All(STEPS_SCHEMA, vol.Length(min=1))}, vol.Length(max=20))
SPEAKERS_SCHEMA = vol.All(
    cv.ensure_list,
    [vol.Schema({vol.Required("speaker"): cv.entity_id, vol.Optional("presence"): vol.Any(None, cv.entity_id)})],
    vol.Length(max=30),
)


def tts_media(hass: Any, sentence: str, engine: str) -> str:
    """The media source of the sentence said by the engine (played by a media player as an announcement)."""
    from homeassistant.components.tts import generate_media_source_id  # noqa: PLC0415 — loaded with tts only

    return generate_media_source_id(hass, sentence, engine)


def _states(value: Any) -> list[str]:
    if value is None:
        return ["off"]
    values = value if isinstance(value, list | tuple) else [value]
    return [str(v) for v in values]


class HubFeatures:
    """Snooze, buttons, images, tags, resolve_when, bursts, voice, escalation steps, events, statistics, inbox."""

    def __init__(self: NotifyHub) -> None:
        self._resolve_unsub: CALLBACK_TYPE | None = None
        self._resolve_watched: frozenset[str] = frozenset()
        self._swept: datetime | None = None  # the last sweep of the snapshots folder
        # One lock per media player: its announcements follow one another (volume read, set, put back).
        self._speaker_locks: dict[str, asyncio.Lock] = {}
        # The phones that refused the last notification: no cloud push, and not connected to Home Assistant.
        self._offline: set[str] = set()
        self._releasing = False  # _release_offline is under way (a slow phone can outlast the tick)

    # ── Lifecycle ───────────────────────────────────────────────────────────

    def features_load(self: NotifyHub) -> None:
        self._watch_resolve()
        self.sweep_images()

    def features_unload(self: NotifyHub) -> None:
        if self._resolve_unsub:
            self._resolve_unsub()
            self._resolve_unsub = None
        self._resolve_watched = frozenset()

    def features_changed(self: NotifyHub) -> None:
        self._watch_resolve()

    async def features_tick(self: NotifyHub, now: datetime) -> bool:
        changed = await self._wake_snoozed(now)
        changed = await self._release_later(now) or changed
        changed = await self._release_offline(now) or changed
        changed = await self._end_bursts(now) or changed
        if self._swept is None or now - self._swept >= SWEEP_EVERY:
            self.sweep_images(now)
        return await self._check_resolved() or changed

    # ── Options ─────────────────────────────────────────────────────────────

    @property
    def snooze_minutes(self: NotifyHub) -> int:
        try:
            return max(1, int(self.options.get(CONF_SNOOZE_MINUTES, DEFAULT_SNOOZE_MINUTES)))
        except (TypeError, ValueError):
            return DEFAULT_SNOOZE_MINUTES

    def escalation_steps(self: NotifyHub, entry: dict[str, Any]) -> list[dict[str, Any]]:
        """The steps this notification follows: its policy's, else (none, or removed since) the hub's; empty: the two
        delays and the SMS service."""
        policies = self.options.get(CONF_ESCALATION_POLICIES) or {}
        return policies.get(entry.get("policy")) or self.options.get(CONF_ESCALATION_STEPS) or []

    def first_escalation(self: NotifyHub, entry: dict[str, Any]) -> float:
        steps = self.escalation_steps(entry)
        if steps:
            return float(steps[0].get("after") or 0)
        return self.escalation[0]

    # ── Events ──────────────────────────────────────────────────────────────

    def fire(self: NotifyHub, kind: str, entry: dict[str, Any], **extra: Any) -> None:
        """`notify_hub_<kind>`, with the notification's id, title, message, priority, source and the extra keys."""
        data = {k: entry.get(k) for k in ("id", "title", "message", "priority", "source", "source_key", "tag")}
        self.hass.bus.async_fire(f"{DOMAIN}_{kind}", {**data, **extra})

    # ── What send was given ─────────────────────────────────────────────────

    def add_extras(
        self: NotifyHub,
        entry: dict[str, Any],
        *,
        actions: list[dict[str, Any]] | None,
        tag: str | None,
        resolve_when: dict[str, Any] | str | None,
        speak: bool | None,
        translations: dict[str, dict[str, str]] | None,
        summary: bool,
        policy: Any,
    ) -> None:
        buttons = []
        for button in (actions or [])[:MAX_ACTIONS]:
            if not isinstance(button, dict) or not str(button.get("title") or "").strip():
                continue
            item = {"title": str(button["title"]).strip()}
            for key in ("action", "uri"):
                if button.get(key):
                    item[key] = str(button[key])
            if isinstance(button.get("data"), dict):
                item["data"] = dict(button["data"])
            buttons.append(item)
        if buttons:
            entry["actions"] = buttons
        if tag:
            entry["tag"] = str(tag)
        if isinstance(resolve_when, str) and resolve_when:
            resolve_when = {"entity_id": resolve_when}
        if isinstance(resolve_when, dict) and resolve_when.get("entity_id"):
            entry["resolve"] = {
                "entity_id": str(resolve_when["entity_id"]),
                "state": _states(resolve_when.get("state")),
            }
        if speak is not None:
            entry["speak"] = bool(speak)
        if isinstance(translations, dict) and translations:
            entry["translations"] = {
                str(lang): {k: str(v) for k, v in values.items() if k in ("title", "message") and v}
                for lang, values in translations.items()
                if isinstance(values, dict)
            }
        if summary:
            entry["summary"] = True
        # Only a critical notification escalates; a name that does not exist never stops it.
        policy = "" if policy is None else str(policy).strip()
        if policy and entry["priority"] == PRIORITY_CRITICAL:
            if policy in (self.options.get(CONF_ESCALATION_POLICIES) or {}):
                entry["policy"] = policy
            else:
                _LOGGER.warning("Notify Hub: no escalation policy named %s, the default escalation is used", policy)

    def localized(self: NotifyHub, entry: dict[str, Any], lang: str | None) -> tuple[str, str]:
        """(title, message) in `lang` when send was given a translation for it (exact code, then base language)."""
        title, message = entry.get("title") or "", entry.get("message") or ""
        table = entry.get("translations") or {}
        if lang and table:
            found = table.get(lang) or table.get(lang.split("-")[0]) or {}
            title, message = found.get("title", title), found.get("message", message)
        return title, message

    # ── Images ──────────────────────────────────────────────────────────────

    async def async_image(self: NotifyHub, entry_id: str, image: str | None, camera: str | None) -> str | None:
        """The image to show: a snapshot of the camera taken now (kept privately, see images.py), the camera's live
        picture when the snapshot fails, else the image given."""
        if not camera:
            return image
        try:
            picture = await camera_picture(self.hass, camera)
            path = image_path(self.hass, entry_id)

            def write() -> None:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(picture)

            await self.hass.async_add_executor_job(write)
        except Exception:  # noqa: BLE001 — no camera, no picture: the live picture instead
            _LOGGER.debug("Notify Hub: no snapshot of %s, its live picture instead", camera)
            return f"/api/camera_proxy/{camera}"
        return image_url(entry_id)

    def forget_images(self: NotifyHub, entries: list[dict[str, Any]]) -> None:
        """Delete the snapshots of the notifications leaving the journal."""
        paths = [image_path(self.hass, e["id"]) for e in entries if is_snapshot(e.get("image"))]
        if not paths:
            return

        def remove() -> None:
            for path in paths:
                with contextlib.suppress(OSError):
                    path.unlink()

        self.hass.async_add_executor_job(remove)

    @callback
    def sweep_images(self: NotifyHub, now: datetime | None = None) -> asyncio.Future[None]:
        """Delete the snapshots no journal entry points to any more (an entry lost before it was saved, a journal
        emptied, a send that failed after its snapshot), once they are older than SWEEP_GRACE: a snapshot just taken
        may not be in the journal yet."""
        self._swept = now or dt_util.utcnow()
        keep = {e["id"] for e in self.journal if is_snapshot(e.get("image"))}
        folder = image_folder(self.hass)
        limit = self._swept.timestamp() - SWEEP_GRACE.total_seconds()

        def sweep() -> None:
            if not folder.is_dir():
                return
            for path in folder.glob("*.jpg"):
                with contextlib.suppress(OSError):
                    if path.stem not in keep and path.stat().st_mtime < limit:
                        path.unlink()

        return self.hass.async_add_executor_job(sweep)

    # ── Tags ────────────────────────────────────────────────────────────────

    def replace_tagged(self: NotifyHub, entry: dict[str, Any]) -> None:
        """The previous open notifications with this tag are replaced: resolved, out of the digest and of the
        escalation (the phones already show the new one in their place)."""
        for past in self.journal:
            if past is not entry and past.get("tag") == entry["tag"] and past["status"] in OPEN_STATUSES:
                past["status"] = STATUS_RESOLVED
                past["replaced_by"] = entry["id"]
                past.pop("next", None)

    # ── Resolve when ────────────────────────────────────────────────────────

    def _condition_met(self: NotifyHub, entry: dict[str, Any]) -> bool:
        cond = entry.get("resolve")
        if not cond:
            return False
        state = self.hass.states.get(cond["entity_id"])
        return state is not None and state.state in cond["state"]

    def resolved_already(self: NotifyHub, entry: dict[str, Any]) -> bool:
        return self._condition_met(entry)

    def _open_with_condition(self: NotifyHub) -> list[dict[str, Any]]:
        since = dt_util.utcnow() - RESOLVE_FOR
        out = []
        for entry in self.journal:
            if dt_util.parse_datetime(entry["time"]) < since:
                break
            if entry.get("resolve") and entry["status"] in OPEN_STATUSES:
                out.append(entry)
        return out

    @callback
    def _watch_resolve(self: NotifyHub) -> None:
        """Follow the entities of the open notifications' resolve_when conditions (only when that set changes)."""
        wanted = frozenset(e["resolve"]["entity_id"] for e in self._open_with_condition())
        if wanted == self._resolve_watched:
            return
        if self._resolve_unsub:
            self._resolve_unsub()
            self._resolve_unsub = None
        self._resolve_watched = wanted
        if wanted:
            self._resolve_unsub = async_track_state_change_event(self.hass, list(wanted), self._on_resolve_state)

    async def _on_resolve_state(self: NotifyHub, _event: Event) -> None:
        if await self._check_resolved():
            self._changed()

    async def _check_resolved(self: NotifyHub) -> bool:
        done = [e for e in self._open_with_condition() if self._condition_met(e)]
        for entry in done:
            await self._resolve(entry, None)
        return bool(done)

    async def _resolve(self: NotifyHub, entry: dict[str, Any], by: str | None) -> None:
        was = entry["status"]
        entry["status"] = STATUS_RESOLVED
        entry["resolved"] = dt_util.utcnow().isoformat()
        if by:
            entry["resolved_by"] = by
        entry.pop("next", None)
        if was in (STATUS_DELIVERED, STATUS_PENDING):
            await self._clear(entry)
        self.fire("resolved", entry, by=by)

    async def async_resolve(
        self: NotifyHub, entry_id: str | None, by: str | None = None, tag: str | None = None
    ) -> int:
        """Resolve one open notification, every open one with that `tag`, or (neither given) every open one with a tag
        / condition: the number done."""
        done = 0
        for entry in self.journal:
            if entry["status"] not in OPEN_STATUSES:
                continue
            if entry_id and entry["id"] != entry_id:
                continue
            if tag and entry.get("tag") != tag:
                continue
            if not entry_id and not tag and not (entry.get("resolve") or entry.get("tag")):
                continue
            await self._resolve(entry, by)
            done += 1
        if done:
            self._changed()
        return done

    # ── Snooze ──────────────────────────────────────────────────────────────

    async def async_snooze(self: NotifyHub, entry_id: str, minutes: float | None, by: str | None = None) -> bool:
        """Remind later: out of the phones now, sent again after `minutes` (default `snooze_minutes`)."""
        entry = next((e for e in self.journal if e["id"] == entry_id), None)
        if entry is None or entry["status"] not in (STATUS_PENDING, STATUS_DELIVERED, STATUS_SNOOZED):
            return False
        minutes = float(minutes or self.snooze_minutes)
        entry["status"] = STATUS_SNOOZED
        entry["next"] = (dt_util.utcnow() + timedelta(minutes=minutes)).isoformat()
        entry["snoozes"] = int(entry.get("snoozes", 0)) + 1
        entry["snoozed_by"] = by
        await self._clear(entry)
        self.fire("snoozed", entry, by=by, minutes=minutes)
        self._changed()
        return True

    async def _wake_snoozed(self: NotifyHub, now: datetime) -> bool:
        due = [
            e
            for e in self.journal
            if e["status"] == STATUS_SNOOZED and e.get("next") and dt_util.parse_datetime(e["next"]) <= now
        ]
        for entry in due:
            # Acknowledged or resolved while the previous one was sent.
            if entry["status"] != STATUS_SNOOZED:
                continue
            entry.pop("next", None)
            ids = set(entry.get("people_ids") or [])
            critical = entry.get("priority") == PRIORITY_CRITICAL
            rule = self.entry_rule(entry)
            if not critical and self.is_quiet(now) and not rule.get("ignore_quiet"):
                # Back during the quiet hours: held for the same people until they end.
                entry["status"] = STATUS_HELD
                entry["requested"] = entry.get("requested") or sorted(ids)
                continue
            targets = [
                p for p in self._targets(entry.get("requested"), present_only=False) if not ids or p["entity_id"] in ids
            ]
            if not critical:
                await self._deliver(entry, targets, chosen=True)
                continue
            entry["status"] = STATUS_PENDING
            status = await self.send_pending(entry, targets, chosen=True)
            if status in (STATUS_DELIVERED, STATUS_OFFLINE):
                entry["stage"] = 0
                entry["next"] = (now + timedelta(minutes=self.first_escalation(entry))).isoformat()
            elif status:
                entry["status"] = status
        return bool(due)

    # ── Buttons ─────────────────────────────────────────────────────────────

    async def async_press(
        self: NotifyHub, entry_id: str, index: int, by: str | None = None, context: Context | None = None
    ) -> bool:
        """A button given to send was pressed: its action runs, the answer is kept, the notification cleared."""
        entry = next((e for e in self.journal if e["id"] == entry_id), None)
        buttons = (entry or {}).get("actions") or []
        if entry is None or not 0 <= index < len(buttons) or entry.get("answer"):
            return False
        button = buttons[index]
        domain, _, service = str(button.get("action") or "").partition(".")
        if domain and service and self.hass.services.has_service(domain, service):
            try:
                await self.hass.services.async_call(
                    domain, service, dict(button.get("data") or {}), blocking=False, context=context
                )
            except Exception:  # noqa: BLE001 — the answer is kept even when its action fails
                _LOGGER.exception("Notify Hub: the action of %s failed", button["title"])
        entry["answer"] = {"title": button["title"], "index": index, "by": by, "time": dt_util.utcnow().isoformat()}
        if entry["status"] in (STATUS_PENDING, STATUS_SNOOZED):
            entry["status"] = STATUS_ACKNOWLEDGED
            entry["acknowledged"] = entry["answer"]["time"]
            entry["acknowledged_by"] = by
        entry.pop("next", None)
        await self._clear(entry)
        self.fire("action", entry, by=by, index=index, button=button["title"], action=button.get("action"))
        self._changed()
        return True

    # ── Per person: their own quiet hours ───────────────────────────────────

    async def _release_later(self: NotifyHub, now: datetime) -> bool:
        changed = False
        quiet = self.is_quiet(now)
        for entry in self.journal:
            if not entry.get("later") or entry["status"] not in (STATUS_HELD, STATUS_DELIVERED, STATUS_OFFLINE):
                continue
            if quiet and not self.entry_rule(entry).get("ignore_quiet"):
                # Their own quiet hours are over, but the house's are not.
                continue
            everyone = {p["entity_id"]: p for p in self._targets(entry.get("requested"), present_only=False)}
            ready = [
                everyone[i] for i in entry["later"] if i in everyone and not self.person_is_quiet(everyone[i], now)
            ]
            gone = [i for i in entry["later"] if i not in everyone]
            if not ready and not gone:
                continue
            entry["later"] = [i for i in entry["later"] if i in everyone and everyone[i] not in ready]
            changed = True
            if ready:
                before = entry["status"]
                await self._deliver(entry, ready, chosen=True)
                if before == STATUS_DELIVERED and entry["status"] != STATUS_DELIVERED:
                    entry["status"] = STATUS_DELIVERED
            if not entry["later"]:
                entry.pop("later")
                if entry["status"] == STATUS_HELD:
                    entry["status"] = STATUS_DELIVERED if entry.get("people") else STATUS_FAILED
        return changed

    # ── Per person: a phone not connected ───────────────────────────────────

    @staticmethod
    def not_connected(service: str, err: Exception) -> bool:
        """Whether a phone refused a notification because it has no cloud push and is not connected now. Its notify
        entity names that error; for its `mobile_app_*` service, it is the only error raised."""
        if not isinstance(err, HomeAssistantError) or isinstance(err, ServiceValidationError):
            return False
        return err.translation_key == NOT_CONNECTED or service.startswith("mobile_app_")

    def _may_reach(self: NotifyHub, channel: str) -> bool:
        """Whether it is worth sending to this phone (its service or its notify entity) again: False for any other
        channel, and while Home Assistant's mobile app integration has no connection from it and no cloud push for
        it; True when that cannot be read."""
        domain, _, service = channel.partition(".")
        is_service = service.startswith("mobile_app_") and self.hass.services.has_service(domain, service)
        entity = None if is_service else er.async_get(self.hass).async_get(channel)
        if not is_service and (entity is None or entity.platform != "mobile_app" or not self.hass.states.get(channel)):
            return False
        try:
            data = self.hass.data["mobile_app"]
            if entity is None:
                webhook = data["notify"].registered_targets[service]
                app = data["config_entries"][webhook].data
            else:
                app = self.hass.config_entries.async_get_entry(entity.config_entry_id).data
                webhook = app["webhook_id"]
            return webhook in data["push_channel"] or "push_url" in app["app_data"]
        except (AttributeError, KeyError, TypeError):
            return True

    async def _release_offline(self: NotifyHub, now: datetime) -> bool:
        """Send what waits for a phone that connected since, the oldest first (a newer one with the same tag then
        takes its place), outside the quiet hours unless critical; given up after OFFLINE_FOR. One run at a time."""
        if self._releasing:
            return False
        self._releasing = True
        try:
            return await self._send_offline(now)
        finally:
            self._releasing = False

    async def _send_offline(self: NotifyHub, now: datetime) -> bool:
        changed = False
        quiet = self.is_quiet(now)
        for entry in list(reversed(self.journal)):
            if not entry.get("offline") or entry["status"] not in _WAITING:
                continue
            if now - dt_util.parse_datetime(entry["time"]) > OFFLINE_FOR:
                entry.pop("offline")
                if entry["status"] == STATUS_OFFLINE:
                    entry["status"] = STATUS_FAILED
                changed = True
                continue
            critical = entry.get("priority") == PRIORITY_CRITICAL
            anytime = critical or self.entry_rule(entry).get("ignore_quiet")
            if quiet and not anytime:
                continue
            for person in self._targets(entry.get("offline"), present_only=False):
                # Acknowledged or resolved while the previous person's was sent: over for everyone.
                if entry["status"] not in _WAITING:
                    break
                if anytime or not self.person_is_quiet(person, now):
                    changed = await self._send_waiting(entry, person, critical) or changed
        return changed

    async def _send_waiting(self: NotifyHub, entry: dict[str, Any], person: dict[str, Any], critical: bool) -> bool:
        lang = await self.language_of(person)
        sent = False
        for channel in person["channels"]:
            if self._may_reach(channel):
                sent = await self._call(channel, entry, critical=critical, lang=lang) or sent
        if not sent:
            return False
        entry["people"] = sorted({*entry["people"], person["name"]})
        entry["people_ids"] = sorted({*(entry.get("people_ids") or []), person["entity_id"]})
        if left := [i for i in entry.get("offline") or [] if i != person["entity_id"]]:
            entry["offline"] = left
        else:
            entry.pop("offline", None)
        if entry["status"] == STATUS_OFFLINE:
            entry["status"] = STATUS_DELIVERED
        return True

    # ── Bursts ──────────────────────────────────────────────────────────────

    def _burst_rule(self: NotifyHub) -> tuple[int, timedelta]:
        try:
            count = int(self.options.get(CONF_BURST_COUNT, DEFAULT_BURST_COUNT))
            minutes = float(self.options.get(CONF_BURST_MINUTES, DEFAULT_BURST_MINUTES))
        except (TypeError, ValueError):
            count, minutes = DEFAULT_BURST_COUNT, DEFAULT_BURST_MINUTES
        return count, timedelta(minutes=minutes)

    def in_burst(self: NotifyHub, entry: dict[str, Any], now: datetime) -> bool:
        """Whether this notification is past its source's burst threshold (then it waits for the summary)."""
        count, window = self._burst_rule()
        if count <= 0 or entry["priority"] == PRIORITY_CRITICAL or entry.get("summary") or not entry["source_key"]:
            return False
        since = now - window
        seen = 0
        first: datetime | None = None
        for past in self.journal:
            when = dt_util.parse_datetime(past["time"])
            if when < since:
                break
            if past.get("source_key") != entry["source_key"]:
                continue
            if past["status"] == STATUS_BURST:
                if dt_util.parse_datetime(past["burst_until"]) > now:
                    # A burst still going on: this one joins it.
                    entry["burst_until"] = past["burst_until"]
                    return True
                continue
            if past["status"] in _COUNTED and not past.get("summary"):
                seen += 1
                first = when
        if seen < count or first is None:
            return False
        entry["burst_until"] = (first + window).isoformat()
        return True

    async def _end_bursts(self: NotifyHub, now: datetime) -> bool:
        groups: dict[tuple[str, tuple[str, ...]], list[dict[str, Any]]] = defaultdict(list)
        for entry in self.journal:
            due = entry["status"] == STATUS_BURST and not entry.get("burst_sent")
            if due and dt_util.parse_datetime(entry["burst_until"]) <= now:
                groups[entry["source_key"], tuple(sorted(entry.get("requested") or []))].append(entry)
        for (key, requested), entries in groups.items():
            for entry in entries:
                entry["burst_sent"] = True
            last = entries[0]
            rank = min(PRIORITIES.index(e["priority"]) for e in entries)
            await self.async_send(
                text(self.hass, "burst", n=len(entries), source=last["source"]),
                title=last["source"],
                priority=PRIORITIES[rank],
                people=list(requested),
                topic=f"burst:{key}:{last['burst_until']}",
                found={"key": key, "name": last["source"], "domain": last.get("domain"), "origin": last.get("origin")},
                summary=True,
            )
        return bool(groups)

    # ── Voice ───────────────────────────────────────────────────────────────

    async def async_announce(self: NotifyHub, entry: dict[str, Any]) -> None:
        """Say it on the speakers of the rooms where someone is: once per notification, for the priorities chosen
        (or `speak` given to send); never during the quiet hours, unless critical."""
        if entry.get("spoken") or "time" not in entry:
            return
        wanted = entry.get("speak")
        if wanted is None:
            # A notification meant for some people only is not said aloud in the rooms, unless asked (speak: true).
            private = bool(entry.get("requested"))
            wanted = not private and entry.get("priority") in (
                self.options.get(CONF_TTS_PRIORITIES) or list(DEFAULT_TTS_PRIORITIES)
            )
        if not wanted or (entry.get("priority") != PRIORITY_CRITICAL and self.is_quiet()):
            return
        speakers = self.speakers_now()
        if not speakers:
            return
        entry["spoken"] = True
        title, message = self.localized(entry, str(self.hass.config.language or "en"))
        sentence = f"{title}. {message}" if title else message
        engine = self.options.get(CONF_TTS_ENGINE) or next(iter(self.hass.states.async_entity_ids("tts")), None)
        for speaker in speakers:
            try:
                if speaker.startswith("assist_satellite."):
                    await self.hass.services.async_call(
                        "assist_satellite", "announce", {"entity_id": speaker, "message": sentence}, blocking=False
                    )
                elif engine:
                    await self._speak(speaker, engine, sentence)
            except Exception:  # noqa: BLE001 — one speaker failing must not stop the others
                _LOGGER.exception("Notify Hub could not announce on %s", speaker)

    async def _speak(self: NotifyHub, speaker: str, engine: str, sentence: str) -> None:
        """Say it on a media player. A player that can announce (it pauses what it plays, then resumes it) gets an
        announcement; any other gets `tts.speak`. With an announcement volume set (`tts_volume`), the player is set
        to it first and, unless `tts_restore` is off, put back to its own volume once the announcement is over — that
        part runs in the background, the notification does not wait for it, and the announcements of one player
        follow one another (a second one does not take the first one's volume for the player's own)."""
        state = self.hass.states.get(speaker)
        attrs = state.attributes if state else {}
        announce = bool(int(attrs.get("supported_features") or 0) & MEDIA_ANNOUNCE)
        lock = self._speaker_locks.get(speaker)
        if self._announce_volume() is None and not announce and not (lock and lock.locked()):
            await self._tts_speak(speaker, engine, sentence, blocking=False)
            return
        self.hass.async_create_background_task(
            self._speak_and_restore(speaker, engine, sentence), f"notify_hub announce on {speaker}"
        )

    def _announce_volume(self: NotifyHub) -> float | None:
        wanted = self.options.get(CONF_TTS_VOLUME)
        return None if wanted in (None, "") else round(float(wanted) / 100, 2)

    async def _tts_speak(self: NotifyHub, speaker: str, engine: str, sentence: str, *, blocking: bool) -> None:
        await self.hass.services.async_call(
            "tts",
            "speak",
            {"entity_id": engine, "media_player_entity_id": speaker, "message": sentence},
            blocking=blocking,
        )

    async def _speak_and_restore(self: NotifyHub, speaker: str, engine: str, sentence: str) -> None:
        lock = self._speaker_locks.setdefault(speaker, asyncio.Lock())
        async with lock:
            call = self.hass.services.async_call
            try:
                # Read once the previous announcement on this player is over: its own volume is back.
                state = self.hass.states.get(speaker)
                attrs = state.attributes if state else {}
                announce = bool(int(attrs.get("supported_features") or 0) & MEDIA_ANNOUNCE)
                before = attrs.get("volume_level")
                target = self._announce_volume()
                change = target is not None and isinstance(before, int | float) and abs(float(before) - target) > 0.005
                if change:
                    await call(
                        "media_player", "volume_set", {"entity_id": speaker, "volume_level": target}, blocking=True
                    )
                if announce:
                    try:
                        await call(
                            "media_player",
                            "play_media",
                            {
                                "entity_id": speaker,
                                "media_content_id": tts_media(self.hass, sentence, engine),
                                "media_content_type": "music",
                                "announce": True,
                            },
                            blocking=True,
                        )
                    except Exception:  # noqa: BLE001 — the player said it could announce: tts.speak instead
                        _LOGGER.warning("Notify Hub: %s could not announce, sent with tts.speak", speaker)
                        announce = False
                if not announce:
                    await self._tts_speak(speaker, engine, sentence, blocking=True)
                if not change or not self.options.get(CONF_TTS_RESTORE, True):
                    return
                await self._wait_spoken(speaker, sentence, announce)
                await call("media_player", "volume_set", {"entity_id": speaker, "volume_level": before}, blocking=True)
            except Exception:  # noqa: BLE001 — a speaker failing must not stop the hub
                _LOGGER.exception("Notify Hub could not announce on %s", speaker)

    async def _wait_spoken(self: NotifyHub, speaker: str, sentence: str, announce: bool) -> None:
        """Until the announcement is over: its spoken length (about 2.5 words a second), then — a player that only
        plays it — for as long as it still plays, within a limit."""
        length = SPEAK_START + len(sentence.split()) / WORDS_PER_SECOND
        await asyncio.sleep(length)
        if announce:
            return
        waited = 0.0
        while waited < length * 2:
            state = self.hass.states.get(speaker)
            if state is None or state.state != "playing":
                return
            await asyncio.sleep(SPEAK_POLL)
            waited += SPEAK_POLL

    def speakers_now(self: NotifyHub) -> list[str]:
        """The speakers whose room is occupied (their presence entity on), or, without one, when someone is home."""
        someone_home = any(p["home"] for p in self.people() if not p["excluded"])
        out = []
        for item in self.options.get(CONF_SPEAKERS) or []:
            if not isinstance(item, dict) or not item.get("speaker"):
                continue
            presence = item.get("presence")
            state = self.hass.states.get(presence) if presence else None
            if (state.state in _ON) if presence else someone_home:
                out.append(str(item["speaker"]))
        return out

    # ── Escalation in steps ─────────────────────────────────────────────────

    def on_call(self: NotifyHub) -> dict[str, Any] | None:
        """The person named by the on-call calendar's current event (its title holds their name or entity id)."""
        calendar = self.options.get(CONF_ON_CALL_CALENDAR)
        state = self.hass.states.get(calendar) if calendar else None
        if state is None or state.state != STATE_ON:
            return None
        title = str(state.attributes.get("message") or "").lower()
        for person in self.people():
            if person["entity_id"].lower() in title or person["name"].lower() in title:
                return person
        return None

    def due_pending(self: NotifyHub, now: datetime) -> list[dict[str, Any]]:
        """The critical notifications waiting for an acknowledgement whose next escalation is due."""
        return [
            e
            for e in self.journal
            if e["status"] == STATUS_PENDING and e.get("next") and dt_util.parse_datetime(e["next"]) <= now
        ]

    async def escalate_step(self: NotifyHub, entry: dict[str, Any], steps: list[dict[str, Any]], now: datetime) -> None:
        stage = int(entry.get("stage", 0))
        if stage >= len(steps):
            entry.pop("next", None)
            return
        step = steps[stage]
        names = list(step.get("people") or [])
        # Everyone, unless the step names people, the person on call, or only channels (an SMS step).
        only_channels = bool(step.get("channels")) and not names and not step.get("on_call")
        targets = [] if only_channels else self._targets(names or None, present_only=False)
        if step.get("on_call") and (person := self.on_call()) and person in self._targets(None, present_only=False):
            targets = [person, *[p for p in targets if p["entity_id"] != person["entity_id"]]] if names else [person]
        if targets and await self.send_pending(entry, targets, chosen=True) is None:
            return
        for channel in step.get("channels") or []:
            if entry["status"] != STATUS_PENDING:
                return
            if await self._call(str(channel), {**entry, "data": {}}, critical=False):
                entry.setdefault("channels_used", []).append(str(channel))
        if entry["status"] != STATUS_PENDING:
            return
        entry["stage"] = stage + 1
        if stage + 1 < len(steps):
            entry["next"] = (now + timedelta(minutes=float(steps[stage + 1].get("after") or 0))).isoformat()
        else:
            entry.pop("next", None)
        self.fire("escalated", entry, stage=stage + 1)

    # ── Statistics ──────────────────────────────────────────────────────────

    def stats(self: NotifyHub, days: int = 7) -> dict[str, Any]:
        """Figures over the last `days`: per day, per priority, per status, per source (count, share, muted,
        acknowledged, mean time to acknowledge), and the noisy sources worth sending to the digest."""
        since = dt_util.utcnow() - timedelta(days=days)
        today = dt_util.now().date()
        per_day = {(today - timedelta(days=i)).isoformat(): 0 for i in range(days - 1, -1, -1)}
        priorities: Counter[str] = Counter()
        statuses: Counter[str] = Counter()
        sources: dict[str, dict[str, Any]] = {}
        ack_times: list[float] = []
        critical = acked = 0
        total = 0
        for entry in self.journal:
            when = dt_util.parse_datetime(entry["time"])
            if when < since:
                break
            if entry.get("summary"):
                continue
            total += 1
            day = dt_util.as_local(when).date().isoformat()
            if day in per_day:
                per_day[day] += 1
            priorities[entry["priority"]] += 1
            statuses[entry["status"]] += 1
            key = self.key_of(entry) or "—"
            src = sources.setdefault(
                key,
                {
                    "key": key,
                    "name": entry.get("source") or key,
                    "domain": entry.get("domain"),
                    "count": 0,
                    "muted": 0,
                    "quiet": 0,
                    "priorities": Counter(),
                },
            )
            src["count"] += 1
            src["priorities"][entry["priority"]] += 1
            if entry["status"] in (STATUS_MUTED, STATUS_DUPLICATE, STATUS_BURST):
                src["quiet"] += 1
            if entry["status"] == STATUS_MUTED:
                src["muted"] += 1
            if entry["priority"] == PRIORITY_CRITICAL:
                critical += 1
                if entry.get("acknowledged"):
                    acked += 1
                    ack_times.append((dt_util.parse_datetime(entry["acknowledged"]) - when).total_seconds() / 60)
        rows = []
        for src in sorted(sources.values(), key=lambda s: -s["count"]):
            rule = self.source_rule(src["key"])
            loud = src["count"] - src["priorities"][PRIORITY_CRITICAL] - src["priorities"]["digest"]
            src["share"] = round(100 * src["count"] / total) if total else 0
            # Noisy: many alerts and infos a day, not already sent to the digest nor muted.
            src["suggest_digest"] = bool(
                loud >= NOISY_PER_DAY * days and rule.get("priority") != "digest" and not rule.get("muted")
            )
            src["icon"], src["color"] = rule.get("icon"), rule.get("color")
            src["priorities"] = dict(src["priorities"])
            rows.append(src)
        return {
            "days": days,
            "total": total,
            "per_day": [{"day": d, "count": n} for d, n in per_day.items()],
            "priorities": dict(priorities),
            "statuses": dict(statuses),
            "sources": rows,
            "critical": critical,
            "acknowledged": acked,
            "ack_rate": round(100 * acked / critical) if critical else None,
            "ack_minutes": round(sum(ack_times) / len(ack_times), 1) if ack_times else None,
        }

    # ── Inbox ───────────────────────────────────────────────────────────────

    def inbox(self: NotifyHub, person: str) -> dict[str, Any]:
        """What the person received (newest first), each flagged unread when newer than what they read."""
        read = self._read.get(person)
        read_at = dt_util.parse_datetime(read) if read else None
        items = []
        unread = 0
        for entry in self.journal:
            if person not in (entry.get("people_ids") or []):
                continue
            new = read_at is None or dt_util.parse_datetime(entry["time"]) > read_at
            unread += new
            if len(items) < INBOX_SIZE:
                items.append(
                    {
                        **{
                            k: entry.get(k)
                            for k in ("id", "time", "title", "message", "priority", "status", "source", "image")
                        },
                        "source_key": self.key_of(entry),
                        "domain": entry.get("domain"),
                        "unread": new,
                        "answer": entry.get("answer"),
                    }
                )
        return {"items": items, "unread": unread}

    def mark_read(self: NotifyHub, person: str) -> None:
        self._read[person] = dt_util.utcnow().isoformat()
        self._changed()
