"""The hub device's triggers: a notification acknowledged, snoozed, resolved, escalated, or one of its buttons pressed
(the `notify_hub_<kind>` events), optionally for one source or one priority."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components.device_automation import DEVICE_TRIGGER_BASE_SCHEMA
from homeassistant.components.homeassistant.triggers import event as event_trigger
from homeassistant.const import CONF_DEVICE_ID, CONF_DOMAIN, CONF_PLATFORM, CONF_TYPE
from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.trigger import TriggerActionType, TriggerInfo
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN, EVENT_KINDS, PRIORITIES

CONF_SOURCE = "source"
CONF_PRIORITY = "priority"

TRIGGER_SCHEMA = DEVICE_TRIGGER_BASE_SCHEMA.extend(
    {
        vol.Required(CONF_TYPE): vol.In(EVENT_KINDS),
        vol.Optional(CONF_SOURCE): cv.string,
        vol.Optional(CONF_PRIORITY): vol.In(PRIORITIES),
    }
)


def _is_hub(hass: HomeAssistant, device_id: str) -> bool:
    device = dr.async_get(hass).async_get(device_id)
    return device is not None and any(ident[0] == DOMAIN for ident in device.identifiers)


async def async_get_triggers(hass: HomeAssistant, device_id: str) -> list[dict[str, Any]]:
    if not _is_hub(hass, device_id):
        return []
    return [
        {CONF_PLATFORM: "device", CONF_DOMAIN: DOMAIN, CONF_DEVICE_ID: device_id, CONF_TYPE: kind}
        for kind in EVENT_KINDS
    ]


async def async_get_trigger_capabilities(hass: HomeAssistant, config: ConfigType) -> dict[str, vol.Schema]:
    return {
        "extra_fields": vol.Schema(
            {vol.Optional(CONF_SOURCE): cv.string, vol.Optional(CONF_PRIORITY): vol.In(PRIORITIES)}
        )
    }


async def async_attach_trigger(
    hass: HomeAssistant, config: ConfigType, action: TriggerActionType, trigger_info: TriggerInfo
) -> CALLBACK_TYPE:
    data: dict[str, Any] = {}
    if config.get(CONF_SOURCE):
        data["source_key"] = config[CONF_SOURCE]
    if config.get(CONF_PRIORITY):
        data["priority"] = config[CONF_PRIORITY]
    event_config = event_trigger.TRIGGER_SCHEMA(
        {
            event_trigger.CONF_PLATFORM: "event",
            event_trigger.CONF_EVENT_TYPE: f"{DOMAIN}_{config[CONF_TYPE]}",
            **({event_trigger.CONF_EVENT_DATA: data} if data else {}),
        }
    )
    return await event_trigger.async_attach_trigger(hass, event_config, action, trigger_info, platform_type="device")
