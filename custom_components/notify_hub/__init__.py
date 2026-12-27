"""Notify Hub: one action for every notification of the house, routed by presence, quiet hours and priority."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import Context, HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import ServiceValidationError, Unauthorized
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import (
    ATTR_ACTIONS,
    ATTR_CAMERA,
    ATTR_DATA,
    ATTR_ID,
    ATTR_IMAGE,
    ATTR_MESSAGE,
    ATTR_MINUTES,
    ATTR_PEOPLE,
    ATTR_POLICY,
    ATTR_PRIORITY,
    ATTR_RESOLVE_WHEN,
    ATTR_SOURCE,
    ATTR_SPEAK,
    ATTR_TAG,
    ATTR_TITLE,
    ATTR_TOPIC,
    ATTR_TRANSLATIONS,
    ATTR_URL,
    DOMAIN,
    MAX_ACTIONS,
    PRIORITIES,
    PRIORITY_INFO,
    SERVICE_ACKNOWLEDGE,
    SERVICE_RESOLVE,
    SERVICE_SEND,
    SERVICE_SEND_DIGEST,
    SERVICE_SNOOZE,
)
from .hub import NotifyHub
from .images import NotifyHubImageView, async_remove_images
from .notify import async_register_notify_service, async_remove_notify_service
from .panel import async_register_panel, async_remove_card, async_unregister_panel
from .websocket import async_register_websocket

PLATFORMS = [Platform.NOTIFY, Platform.SENSOR, Platform.SWITCH]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type NotifyHubConfigEntry = ConfigEntry[NotifyHub]

# The extras of send (features.py), shared with notify.notify_hub's data.
ACTION_SCHEMA = vol.Schema(
    {
        vol.Required("title"): cv.string,
        vol.Exclusive("action", "do"): cv.string,
        vol.Exclusive("uri", "do"): cv.string,
        vol.Optional("data"): dict,
    }
)
RESOLVE_WHEN_SCHEMA = vol.Any(
    cv.entity_id,
    vol.Schema({vol.Required("entity_id"): cv.entity_id, vol.Optional("state"): vol.Any(cv.string, [cv.string])}),
)
EXTRA_FIELDS = {
    vol.Optional(ATTR_ACTIONS): vol.All(cv.ensure_list, [ACTION_SCHEMA], vol.Length(max=MAX_ACTIONS)),
    vol.Optional(ATTR_IMAGE): cv.string,
    vol.Optional(ATTR_CAMERA): cv.entity_domain("camera"),
    vol.Optional(ATTR_TAG): cv.string,
    vol.Optional(ATTR_POLICY): object,  # anything: a wrong policy never stops a critical notification
    vol.Optional(ATTR_RESOLVE_WHEN): RESOLVE_WHEN_SCHEMA,
    vol.Optional(ATTR_SPEAK): cv.boolean,
    vol.Optional(ATTR_TRANSLATIONS): {
        cv.string: {vol.Optional("title"): cv.string, vol.Optional("message"): cv.string}
    },
}
EXTRA_KEYS = (
    ATTR_ACTIONS,
    ATTR_IMAGE,
    ATTR_CAMERA,
    ATTR_TAG,
    ATTR_POLICY,
    ATTR_RESOLVE_WHEN,
    ATTR_SPEAK,
    ATTR_TRANSLATIONS,
)

SEND_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_MESSAGE): cv.string,
        vol.Optional(ATTR_TITLE): cv.string,
        vol.Optional(ATTR_PRIORITY, default=PRIORITY_INFO): vol.In(PRIORITIES),
        vol.Optional(ATTR_TOPIC): cv.string,
        vol.Optional(ATTR_SOURCE): cv.string,
        vol.Optional(ATTR_PEOPLE): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional(ATTR_URL): cv.string,
        vol.Optional(ATTR_DATA): dict,
        **EXTRA_FIELDS,
    }
)
ACK_SCHEMA = vol.Schema({vol.Optional(ATTR_ID): cv.string})
SNOOZE_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ID): cv.string,
        vol.Optional(ATTR_MINUTES): vol.All(vol.Coerce(float), vol.Range(min=1, max=1440)),
    }
)
RESOLVE_SCHEMA = vol.Schema({vol.Optional(ATTR_ID): cv.string, vol.Optional(ATTR_TAG): cv.string})


async def check_actions(hass: HomeAssistant, context: Context, actions: list[dict[str, Any]] | None) -> None:
    """Buttons that run an action are for the automations and the administrators: a button pressed by someone else
    (an administrator on their phone) must not run what its author could not run."""
    if not context.user_id or not any(b.get("action") for b in actions or []):
        return
    user = await hass.auth.async_get_user(context.user_id)
    if user is None or not user.is_admin:
        raise Unauthorized(context=context)


def hub_of(hass: HomeAssistant) -> NotifyHub:
    """The loaded hub (single config entry)."""
    # async_entries + state, not async_loaded_entries: that one only exists since Home Assistant 2025.x, and the
    # minimum supported here is 2024.12.
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            return entry.runtime_data
    raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_loaded")


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    async def send(call: ServiceCall) -> ServiceResponse:
        data = dict(call.data)
        await check_actions(hass, call.context, data.get(ATTR_ACTIONS))
        entry = await hub_of(hass).async_send(
            data.pop(ATTR_MESSAGE),
            title=data.get(ATTR_TITLE),
            priority=data.get(ATTR_PRIORITY, PRIORITY_INFO),
            topic=data.get(ATTR_TOPIC),
            source=data.get(ATTR_SOURCE),
            people=data.get(ATTR_PEOPLE),
            url=data.get(ATTR_URL),
            data=data.get(ATTR_DATA),
            context=call.context,
            **{key: data[key] for key in EXTRA_KEYS if key in data},
        )
        return {
            "id": entry["id"],
            "status": entry["status"],
            "people": entry["people"],
            "source": entry["source_key"],
        }

    async def acknowledge(call: ServiceCall) -> ServiceResponse:
        user = await hass.auth.async_get_user(call.context.user_id) if call.context.user_id else None
        count = await hub_of(hass).async_acknowledge(call.data.get(ATTR_ID), user.name if user else None)
        return {"acknowledged": count}

    async def send_digest(call: ServiceCall) -> ServiceResponse:
        return {"sent": await hub_of(hass).async_send_digest()}

    async def _user(call: ServiceCall) -> str | None:
        user = await hass.auth.async_get_user(call.context.user_id) if call.context.user_id else None
        return user.name if user else None

    async def snooze(call: ServiceCall) -> ServiceResponse:
        done = await hub_of(hass).async_snooze(call.data[ATTR_ID], call.data.get(ATTR_MINUTES), await _user(call))
        return {"snoozed": done}

    async def resolve(call: ServiceCall) -> ServiceResponse:
        done = await hub_of(hass).async_resolve(call.data.get(ATTR_ID), await _user(call), call.data.get(ATTR_TAG))
        return {"resolved": done}

    hass.services.async_register(DOMAIN, SERVICE_SEND, send, SEND_SCHEMA, supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(
        DOMAIN, SERVICE_ACKNOWLEDGE, acknowledge, ACK_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SEND_DIGEST, send_digest, vol.Schema({}), supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SNOOZE, snooze, SNOOZE_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(
        DOMAIN, SERVICE_RESOLVE, resolve, RESOLVE_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    async_register_websocket(hass)
    if getattr(hass, "http", None) is not None:  # no web server (tests): no snapshots to serve
        hass.http.register_view(NotifyHubImageView(hass))
    return True


async def async_setup_entry(hass: HomeAssistant, entry: NotifyHubConfigEntry) -> bool:
    hub = NotifyHub(hass, entry)
    await hub.async_load()
    entry.runtime_data = hub
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    async_register_notify_service(hass, hub)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    await async_register_panel(hass)
    return True


async def _async_options_updated(hass: HomeAssistant, entry: NotifyHubConfigEntry) -> None:
    # The options are read live by the hub: the captures follow them, the entities and the panel show them.
    entry.runtime_data.async_options_updated()


async def async_unload_entry(hass: HomeAssistant, entry: NotifyHubConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        async_remove_notify_service(hass)
        await entry.runtime_data.async_unload()
        async_unregister_panel(hass)
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: NotifyHubConfigEntry) -> None:
    """The integration removed: its card leaves the dashboard resources, its snapshots are deleted."""
    await async_remove_card(hass)
    await async_remove_images(hass)
