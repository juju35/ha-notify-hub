"""WebSocket commands of the panel: its state, acknowledge, send a test or the digest now, save the options, the
migration assistant (for the administrators), and "My notifications" (for every user: what the person linked to their
account receives; an administrator may open anyone's, "View as")."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, Unauthorized

from .capture import CAPTURE_RULES_SCHEMA
from .const import (
    CONF_AWAY_MODE,
    CONF_BURST_COUNT,
    CONF_BURST_MINUTES,
    CONF_CAPTURE_DELAY,
    CONF_CAPTURE_GRACE,
    CONF_CAPTURE_PERSISTENT,
    CONF_CAPTURE_REPAIRS,
    CONF_CAPTURE_RULES,
    CONF_DEDUP_MINUTES,
    CONF_DIGEST_TIMES,
    CONF_DND,
    CONF_ESCALATION_MINUTES,
    CONF_ESCALATION_POLICIES,
    CONF_ESCALATION_STEPS,
    CONF_EXCLUDED_PEOPLE,
    CONF_HIDE_HEADER,
    CONF_LANGUAGES,
    CONF_NAMED_ONLY,
    CONF_ON_CALL_CALENDAR,
    CONF_PEOPLE,
    CONF_PERSON_QUIET,
    CONF_PHONE_HEADER,
    CONF_PRESENCE,
    CONF_QUIET_ENABLED,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_RETENTION_DAYS,
    CONF_SMS_SERVICE,
    CONF_SNOOZE_ALERTS,
    CONF_SNOOZE_MINUTES,
    CONF_SOURCES,
    CONF_SPEAKERS,
    CONF_SUBSCRIPTIONS,
    CONF_TTS_ENGINE,
    CONF_TTS_PRIORITIES,
    CONF_TTS_RESTORE,
    CONF_TTS_VOLUME,
    DOMAIN,
    HIDE_HEADER_MODES,
    MAX_JOURNAL,
    OPTIONAL_PRIORITIES,
    PHONE_HEADERS,
    PRIORITIES,
    PRIORITY_INFO,
    VERSION,
)
from .features import POLICIES_SCHEMA, SPEAKERS_SCHEMA, STEPS_SCHEMA
from .hub import NotifyHub, parse_time
from .migration import async_apply, async_scan
from .sources import SOURCES_SCHEMA, async_check_sources, integrations

# What the panel may change, and how each value is checked.
OPTION_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_QUIET_ENABLED): bool,
        vol.Optional(CONF_QUIET_START): str,
        vol.Optional(CONF_QUIET_END): str,
        vol.Optional(CONF_DEDUP_MINUTES): vol.All(vol.Coerce(int), vol.Range(min=0, max=1440)),
        vol.Optional(CONF_DIGEST_TIMES): [str],
        vol.Optional(CONF_ESCALATION_MINUTES): vol.All(
            [vol.All(vol.Coerce(int), vol.Range(min=1, max=240))], vol.Length(2, 2)
        ),
        vol.Optional(CONF_SMS_SERVICE): vol.Any(None, str),
        vol.Optional(CONF_AWAY_MODE): bool,
        vol.Optional(CONF_RETENTION_DAYS): vol.All(vol.Coerce(int), vol.Range(min=1, max=90)),
        vol.Optional(CONF_PEOPLE): {str: [str]},
        vol.Optional(CONF_NAMED_ONLY): [str],
        vol.Optional(CONF_EXCLUDED_PEOPLE): [str],
        vol.Optional(CONF_PRESENCE): {str: vol.Any(None, str)},
        vol.Optional(CONF_HIDE_HEADER): vol.In(HIDE_HEADER_MODES),
        vol.Optional(CONF_PHONE_HEADER): vol.In(PHONE_HEADERS),
        vol.Optional(CONF_SOURCES): SOURCES_SCHEMA,
        vol.Optional(CONF_CAPTURE_PERSISTENT): bool,
        vol.Optional(CONF_CAPTURE_REPAIRS): bool,
        vol.Optional(CONF_CAPTURE_GRACE): vol.All(vol.Coerce(int), vol.Range(min=0, max=120)),
        vol.Optional(CONF_CAPTURE_DELAY): vol.All(vol.Coerce(int), vol.Range(min=0, max=1440)),
        vol.Optional(CONF_CAPTURE_RULES): CAPTURE_RULES_SCHEMA,
        vol.Optional(CONF_SNOOZE_MINUTES): vol.All(vol.Coerce(int), vol.Range(min=1, max=1440)),
        vol.Optional(CONF_SNOOZE_ALERTS): bool,
        vol.Optional(CONF_BURST_COUNT): vol.All(vol.Coerce(int), vol.Range(min=0, max=100)),
        vol.Optional(CONF_BURST_MINUTES): vol.All(vol.Coerce(int), vol.Range(min=1, max=120)),
        vol.Optional(CONF_TTS_ENGINE): vol.Any(None, str),
        vol.Optional(CONF_TTS_PRIORITIES): [vol.In(PRIORITIES)],
        vol.Optional(CONF_TTS_VOLUME): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=0, max=100))),
        vol.Optional(CONF_TTS_RESTORE): bool,
        vol.Optional(CONF_SPEAKERS): SPEAKERS_SCHEMA,
        vol.Optional(CONF_ESCALATION_STEPS): STEPS_SCHEMA,
        vol.Optional(CONF_ESCALATION_POLICIES): POLICIES_SCHEMA,
        vol.Optional(CONF_ON_CALL_CALENDAR): vol.Any(None, str),
        vol.Optional(CONF_LANGUAGES): {str: vol.Any(None, str)},
        vol.Optional(CONF_DND): {str: vol.Any(None, str)},
        vol.Optional(CONF_PERSON_QUIET): {str: vol.Any(None, {vol.Optional("start"): str, vol.Optional("end"): str})},
    }
)


def _hub(hass: HomeAssistant) -> NotifyHub | None:
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            return entry.runtime_data
    return None


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    for command in (
        ws_state,
        ws_acknowledge,
        ws_test,
        ws_digest,
        ws_save,
        ws_mine,
        ws_mine_save,
        ws_mine_read,
        ws_snooze,
        ws_resolve,
        ws_press,
        ws_stats,
        ws_migration_scan,
        ws_migration_apply,
    ):
        websocket_api.async_register_command(hass, command)


def _not_loaded(connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    connection.send_error(msg["id"], "not_loaded", "Notify Hub is not set up")


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/state",
        vol.Optional("limit", default=200): vol.All(int, vol.Range(min=1, max=MAX_JOURNAL)),
    }
)
@callback
def ws_state(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Everything the panel shows: journal, counts, people and their channels, options, notify services."""
    hub = _hub(hass)
    if hub is None:
        _not_loaded(connection, msg)
        return
    connection.send_result(
        msg["id"],
        {
            "version": VERSION,
            **hub.summary(msg["limit"]),
            "people": hub.people(),
            "services": hub.notify_services(),
            "sources": hub.sources(),
            "integrations": integrations(hass),
            "options": dict(hub.entry.options),
            "on_call": (hub.on_call() or {}).get("name"),
            "speakers_now": hub.speakers_now(),
            "tts": hass.states.async_entity_ids("tts"),
            "languages": sorted(_LANGUAGES),
        },
    )


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/acknowledge", vol.Optional("entry"): str})
@websocket_api.async_response
async def ws_acknowledge(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    hub = _hub(hass)
    if hub is None:
        _not_loaded(connection, msg)
        return
    user = connection.user
    count = await hub.async_acknowledge(msg.get("entry"), user.name if user else None)
    connection.send_result(msg["id"], {"acknowledged": count})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/test",
        vol.Optional("priority", default=PRIORITY_INFO): vol.In(PRIORITIES),
        vol.Optional("message", default="Notify Hub test"): str,
    }
)
@websocket_api.async_response
async def ws_test(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    hub = _hub(hass)
    if hub is None:
        _not_loaded(connection, msg)
        return
    entry = await hub.async_send(
        msg["message"], title="Notify Hub", priority=msg["priority"], source=DOMAIN, topic=f"test:{msg['id']}"
    )
    connection.send_result(msg["id"], {"status": entry["status"], "people": entry["people"]})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/digest"})
@websocket_api.async_response
async def ws_digest(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    hub = _hub(hass)
    if hub is None:
        _not_loaded(connection, msg)
        return
    connection.send_result(msg["id"], {"sent": await hub.async_send_digest()})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/save", vol.Required("options"): dict})
@websocket_api.async_response
async def ws_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Merge the changed options into the entry's; a person with no channel listed goes back to the ones found."""
    hub = _hub(hass)
    if hub is None:
        _not_loaded(connection, msg)
        return
    try:
        changes = OPTION_SCHEMA(msg["options"])
    except vol.Invalid as err:
        connection.send_error(msg["id"], "invalid", str(err))
        return
    for key, default in ((CONF_QUIET_START, "22:00"), (CONF_QUIET_END, "07:00")):
        if key in changes:
            changes[key] = parse_time(changes[key], default).strftime("%H:%M")
    if CONF_DIGEST_TIMES in changes:
        changes[CONF_DIGEST_TIMES] = sorted(
            {parse_time(t, "08:00").strftime("%H:%M") for t in changes[CONF_DIGEST_TIMES]}
        )
    if CONF_PEOPLE in changes:
        changes[CONF_PEOPLE] = {person: channels for person, channels in changes[CONF_PEOPLE].items() if channels}
    if CONF_NAMED_ONLY in changes:
        changes[CONF_NAMED_ONLY] = sorted(set(changes[CONF_NAMED_ONLY]))
    if CONF_EXCLUDED_PEOPLE in changes:
        changes[CONF_EXCLUDED_PEOPLE] = sorted(set(changes[CONF_EXCLUDED_PEOPLE]))
    if CONF_PRESENCE in changes:
        changes[CONF_PRESENCE] = {
            person: entity.strip() for person, entity in changes[CONF_PRESENCE].items() if (entity or "").strip()
        }
    if CONF_SOURCES in changes:
        try:
            changes[CONF_SOURCES] = await async_check_sources(hass, changes[CONF_SOURCES])
        except vol.Invalid as err:
            connection.send_error(msg["id"], "invalid", str(err))
            return
    for key in (CONF_LANGUAGES, CONF_DND):
        if key in changes:
            changes[key] = {person: value.strip() for person, value in changes[key].items() if (value or "").strip()}
    if CONF_PERSON_QUIET in changes:
        changes[CONF_PERSON_QUIET] = {
            person: {
                "start": parse_time(window["start"], "22:00").strftime("%H:%M"),
                "end": parse_time(window["end"], "07:00").strftime("%H:%M"),
            }
            for person, window in changes[CONF_PERSON_QUIET].items()
            if window and window.get("start") and window.get("end")
        }
    options = {**hub.entry.options, **changes}
    for key in (CONF_SMS_SERVICE, CONF_TTS_ENGINE, CONF_ON_CALL_CALENDAR):
        if not options.get(key):
            options.pop(key, None)
    if options.get(CONF_TTS_VOLUME) is None:
        options.pop(CONF_TTS_VOLUME, None)
    hass.config_entries.async_update_entry(hub.entry, options=options)
    connection.send_result(msg["id"], {"options": options})


# The languages a person's notifications can be written in (the ones the hub's texts exist in).
_LANGUAGES = (
    "en", "fr", "de", "es", "it", "nl", "pt", "pl", "sr", "sr-Latn", "ro",
    "da", "sv", "bg", "ru", "uk", "hu", "sk", "cs", "sl", "lv", "el",
)  # fmt: skip


async def _user_name(connection: websocket_api.ActiveConnection) -> str | None:
    return connection.user.name if connection.user else None


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/snooze",
        vol.Required("entry"): str,
        vol.Optional("minutes"): vol.All(vol.Coerce(float), vol.Range(min=1, max=1440)),
    }
)
@websocket_api.async_response
async def ws_snooze(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    hub = _hub(hass)
    if hub is None:
        _not_loaded(connection, msg)
        return
    done = await hub.async_snooze(msg["entry"], msg.get("minutes"), await _user_name(connection))
    connection.send_result(msg["id"], {"snoozed": done})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/resolve", vol.Required("entry"): str})
@websocket_api.async_response
async def ws_resolve(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    if (hub := _hub(hass)) is None:
        return _not_loaded(connection, msg)
    connection.send_result(msg["id"], {"resolved": await hub.async_resolve(msg["entry"], await _user_name(connection))})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/press", vol.Required("entry"): str, vol.Required("index"): vol.Coerce(int)}
)
@websocket_api.async_response
async def ws_press(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A button of a notification, pressed in the panel: its action runs as on the phone."""
    hub = _hub(hass)
    if hub is None:
        _not_loaded(connection, msg)
        return
    done = await hub.async_press(msg["entry"], msg["index"], await _user_name(connection), connection.context(msg))
    connection.send_result(msg["id"], {"pressed": done})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/stats", vol.Optional("days", default=7): vol.All(int, vol.Range(min=1, max=90))}
)
@callback
def ws_stats(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    if (hub := _hub(hass)) is None:
        return _not_loaded(connection, msg)
    connection.send_result(msg["id"], {**hub.stats(msg["days"]), "retention": hub.options.get(CONF_RETENTION_DAYS, 7)})


# The most sources a person can turn off (far more than a home has; keeps a user from bloating the options).
MAX_TURNED_OFF = 200


def _mine(hub: NotifyHub, person: dict[str, Any] | None) -> dict[str, Any]:
    """What the "My notifications" tab shows: the user's person (None when no person is linked to their account),
    the sources they can turn off (name and look only), the priorities they can turn off, and their choices."""
    return {
        "person": {k: person[k] for k in ("entity_id", "name", "picture", "excluded")} if person else None,
        "sources": [
            {
                "key": src["key"],
                "name": src["name"],
                "domain": src.get("domain"),
                "icon": (src.get("rule") or {}).get("icon"),
                "color": (src.get("rule") or {}).get("color"),
            }
            for src in hub.sources()
        ],
        "priorities": list(OPTIONAL_PRIORITIES),
        "subscription": person["subscription"] if person else {"sources": [], "priorities": []},
        "inbox": hub.inbox(person["entity_id"]) if person else {"items": [], "unread": 0},
    }


def _person_for(
    hub: NotifyHub, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> dict[str, Any] | None:
    """The person the request is about: the one linked to the user, or — an administrator's "View as" — the one
    named by `person`. Raises Unauthorized when a user who is not an administrator names one."""
    wanted = msg.get("person")
    if wanted:
        if not connection.user.is_admin:
            raise Unauthorized
        return next((p for p in hub.people() if p["entity_id"] == wanted), None)
    return hub.person_of_user(connection.user.id)


def _own_person(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> tuple[NotifyHub, dict[str, Any]] | None:
    """The hub and the person the request is about (_person_for); None (the error sent) when either is missing."""
    hub = _hub(hass)
    if hub is None:
        _not_loaded(connection, msg)
        return None
    person = _person_for(hub, connection, msg)
    if person is None:
        connection.send_error(msg["id"], "no_person", "No person is linked to this user")
        return None
    return hub, person


# An administrator's "View as": the person whose "My notifications" are shown and changed.
_AS = {vol.Optional("person"): vol.All(str, vol.Length(max=255))}


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/mine", **_AS})
@callback
def ws_mine(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Any user: the notifications the person linked to their account receives (an administrator: anyone's)."""
    hub = _hub(hass)
    if hub is None:
        _not_loaded(connection, msg)
        return
    # How the panel looks, for the users who can't read its options
    look = {CONF_PHONE_HEADER: hub.entry.options.get(CONF_PHONE_HEADER, "normal")}
    connection.send_result(msg["id"], {**_mine(hub, _person_for(hub, connection, msg)), **look})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/mine/save",
        vol.Required("sources"): vol.All([vol.All(str, vol.Length(max=255))], vol.Length(max=MAX_TURNED_OFF)),
        vol.Required("priorities"): [vol.In(OPTIONAL_PRIORITIES)],
        **_AS,
    }
)
@callback
def ws_mine_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Any user: save what the person linked to their account turned off — only theirs, never another person's
    (an administrator, with `person`: that person's)."""
    if (found := _own_person(hass, connection, msg)) is None:
        return
    hub, person = found
    choice = {"sources": sorted(set(msg["sources"])), "priorities": sorted(set(msg["priorities"]))}
    subscriptions = dict(hub.entry.options.get(CONF_SUBSCRIPTIONS) or {})
    if choice["sources"] or choice["priorities"]:
        subscriptions[person["entity_id"]] = choice
    else:
        subscriptions.pop(person["entity_id"], None)
    options = {**hub.entry.options, CONF_SUBSCRIPTIONS: subscriptions}
    if not subscriptions:
        options.pop(CONF_SUBSCRIPTIONS)
    hass.config_entries.async_update_entry(hub.entry, options=options)
    connection.send_result(msg["id"], _mine(hub, _person_for(hub, connection, msg)))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/mine/read", **_AS})
@callback
def ws_mine_read(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Any user: their inbox read up to now — only theirs (an administrator, with `person`: that person's)."""
    if (found := _own_person(hass, connection, msg)) is None:
        return
    hub, person = found
    hub.mark_read(person["entity_id"])
    connection.send_result(msg["id"], _mine(hub, _person_for(hub, connection, msg)))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/migration/scan"})
@websocket_api.async_response
async def ws_migration_scan(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """The automations and scripts that send to a phone directly, with the step the hub would use (migration.py)."""
    if (hub := _hub(hass)) is None:
        return _not_loaded(connection, msg)
    connection.send_result(msg["id"], await async_scan(hub))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/migration/apply",
        vol.Required("ids"): vol.All([vol.All(str, vol.Length(max=500))], vol.Length(min=1, max=500)),
    }
)
@websocket_api.async_response
async def ws_migration_apply(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Rewrite the steps picked, after a copy of each file changed; the automations or scripts reloaded."""
    if (hub := _hub(hass)) is None:
        return _not_loaded(connection, msg)
    try:
        result = await async_apply(hub, msg["ids"])
    except (OSError, HomeAssistantError) as err:
        connection.send_error(msg["id"], "migration_failed", str(err))
        return
    connection.send_result(msg["id"], result)
