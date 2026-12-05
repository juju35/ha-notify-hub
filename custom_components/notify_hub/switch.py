"""The away mode as a switch, so an automation (a holiday calendar, everyone leaving) can turn it on and off: with
nobody home, the infos go to everyone instead of waiting for the digest."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_AWAY_MODE, DOMAIN, TITLE
from .hub import NotifyHub


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([AwayModeSwitch(entry.runtime_data)])


class AwayModeSwitch(SwitchEntity):
    """The hub's away mode (option `away_mode`)."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "away_mode"

    def __init__(self, hub: NotifyHub) -> None:
        self.hub = hub
        self._attr_unique_id = f"{hub.entry.entry_id}_away_mode"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, hub.entry.entry_id)},
            name=TITLE,
            manufacturer="juju35",
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.hub.async_add_listener(self.async_write_ha_state))

    @property
    def is_on(self) -> bool:
        return bool(self.hub.options.get(CONF_AWAY_MODE, False))

    async def async_turn_on(self, **_kwargs: Any) -> None:
        self._set(True)

    async def async_turn_off(self, **_kwargs: Any) -> None:
        self._set(False)

    def _set(self, value: bool) -> None:
        self.hass.config_entries.async_update_entry(
            self.hub.entry, options={**self.hub.entry.options, CONF_AWAY_MODE: value}
        )
