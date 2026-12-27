"""Config flow: one hub, nothing to ask. Options, in three steps: the rules (quiet hours, duplicates, digests,
escalation — also in the panel's Rules and Settings tabs), the sources (each source's rule as YAML, the captured
notifications — also in the panel's Sources tab) and the extras (reminders, bursts, voice announcements, escalation
in steps and the on-call calendar, as YAML — also in the panel's Rules and Settings tabs)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    ObjectSelector,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TimeSelector,
)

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
    CONF_ESCALATION_MINUTES,
    CONF_ESCALATION_POLICIES,
    CONF_ESCALATION_STEPS,
    CONF_ON_CALL_CALENDAR,
    CONF_QUIET_ENABLED,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_RETENTION_DAYS,
    CONF_SMS_SERVICE,
    CONF_SNOOZE_ALERTS,
    CONF_SNOOZE_MINUTES,
    CONF_SOURCES,
    CONF_SPEAKERS,
    CONF_TTS_ENGINE,
    CONF_TTS_PRIORITIES,
    CONF_TTS_RESTORE,
    CONF_TTS_VOLUME,
    DEFAULT_BURST_COUNT,
    DEFAULT_BURST_MINUTES,
    DEFAULT_DEDUP_MINUTES,
    DEFAULT_DIGEST_TIMES,
    DEFAULT_ESCALATION_MINUTES,
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_START,
    DEFAULT_RETENTION_DAYS,
    DEFAULT_SNOOZE_MINUTES,
    DEFAULT_TTS_PRIORITIES,
    DOMAIN,
    PRIORITIES,
    TITLE,
)
from .features import POLICIES_SCHEMA, SPEAKERS_SCHEMA, STEPS_SCHEMA
from .hub import parse_time
from .sources import SOURCES_SCHEMA, async_check_sources


def default_options() -> dict[str, Any]:
    return {
        CONF_QUIET_ENABLED: True,
        CONF_QUIET_START: DEFAULT_QUIET_START,
        CONF_QUIET_END: DEFAULT_QUIET_END,
        CONF_DEDUP_MINUTES: DEFAULT_DEDUP_MINUTES,
        CONF_DIGEST_TIMES: list(DEFAULT_DIGEST_TIMES),
        CONF_ESCALATION_MINUTES: list(DEFAULT_ESCALATION_MINUTES),
        CONF_AWAY_MODE: False,
        CONF_RETENTION_DAYS: DEFAULT_RETENTION_DAYS,
    }


def _minutes(minimum: int, maximum: int) -> NumberSelector:
    return NumberSelector(
        NumberSelectorConfig(min=minimum, max=maximum, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="min")
    )


class NotifyHubConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is not None:
            return self.async_create_entry(title=TITLE, data={}, options=default_options())
        return self.async_show_form(step_id="user")

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return NotifyHubOptionsFlow()


class NotifyHubOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_show_menu(step_id="init", menu_options=["rules", "sources", "extras"])

    async def async_step_extras(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Reminders, bursts, voice announcements, escalation in steps and policies (YAML) and on-call."""
        errors: dict[str, str] = {}
        current = self.config_entry.options
        if user_input is not None:
            try:
                speakers = SPEAKERS_SCHEMA(user_input.get(CONF_SPEAKERS) or [])
            except vol.Invalid:
                errors[CONF_SPEAKERS] = "invalid_speakers"
            try:
                steps = STEPS_SCHEMA(user_input.get(CONF_ESCALATION_STEPS) or [])
            except vol.Invalid:
                errors[CONF_ESCALATION_STEPS] = "invalid_steps"
            try:
                policies = POLICIES_SCHEMA(user_input.get(CONF_ESCALATION_POLICIES) or {})
            except vol.Invalid:
                errors[CONF_ESCALATION_POLICIES] = "invalid_policies"
            if not errors:
                data = {
                    **current,
                    CONF_SNOOZE_MINUTES: int(user_input[CONF_SNOOZE_MINUTES]),
                    CONF_SNOOZE_ALERTS: bool(user_input[CONF_SNOOZE_ALERTS]),
                    CONF_BURST_COUNT: int(user_input[CONF_BURST_COUNT]),
                    CONF_BURST_MINUTES: int(user_input[CONF_BURST_MINUTES]),
                    CONF_TTS_ENGINE: user_input.get(CONF_TTS_ENGINE),
                    CONF_TTS_PRIORITIES: list(user_input.get(CONF_TTS_PRIORITIES) or []),
                    CONF_TTS_VOLUME: user_input.get(CONF_TTS_VOLUME),
                    CONF_TTS_RESTORE: bool(user_input.get(CONF_TTS_RESTORE, True)),
                    CONF_SPEAKERS: speakers,
                    CONF_ESCALATION_STEPS: steps,
                    CONF_ESCALATION_POLICIES: policies,
                    CONF_ON_CALL_CALENDAR: user_input.get(CONF_ON_CALL_CALENDAR),
                }
                for key in (
                    CONF_TTS_ENGINE,
                    CONF_SPEAKERS,
                    CONF_ESCALATION_STEPS,
                    CONF_ESCALATION_POLICIES,
                    CONF_ON_CALL_CALENDAR,
                ):
                    if not data[key]:
                        data.pop(key)
                if data[CONF_TTS_VOLUME] in (None, ""):
                    data.pop(CONF_TTS_VOLUME)
                else:
                    data[CONF_TTS_VOLUME] = int(data[CONF_TTS_VOLUME])
                return self.async_create_entry(data=data)
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SNOOZE_MINUTES, default=int(current.get(CONF_SNOOZE_MINUTES, DEFAULT_SNOOZE_MINUTES))
                ): _minutes(1, 1440),
                vol.Required(
                    CONF_SNOOZE_ALERTS, default=bool(current.get(CONF_SNOOZE_ALERTS, True))
                ): BooleanSelector(),
                vol.Required(
                    CONF_BURST_COUNT, default=int(current.get(CONF_BURST_COUNT, DEFAULT_BURST_COUNT))
                ): NumberSelector(NumberSelectorConfig(min=0, max=100, step=1, mode=NumberSelectorMode.BOX)),
                vol.Required(
                    CONF_BURST_MINUTES, default=int(current.get(CONF_BURST_MINUTES, DEFAULT_BURST_MINUTES))
                ): _minutes(1, 120),
                vol.Optional(
                    CONF_TTS_ENGINE, description={"suggested_value": current.get(CONF_TTS_ENGINE)}
                ): EntitySelector(EntitySelectorConfig(domain="tts")),
                vol.Optional(
                    CONF_TTS_PRIORITIES,
                    default=list(current.get(CONF_TTS_PRIORITIES, list(DEFAULT_TTS_PRIORITIES))),
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=list(PRIORITIES),
                        multiple=True,
                        translation_key="priority",
                        mode=SelectSelectorMode.LIST,
                    )
                ),
                vol.Optional(
                    CONF_TTS_VOLUME, description={"suggested_value": current.get(CONF_TTS_VOLUME)}
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=0, max=100, step=1, unit_of_measurement="%", mode=NumberSelectorMode.SLIDER
                    )
                ),
                vol.Required(CONF_TTS_RESTORE, default=bool(current.get(CONF_TTS_RESTORE, True))): BooleanSelector(),
                vol.Optional(
                    CONF_SPEAKERS, description={"suggested_value": list(current.get(CONF_SPEAKERS) or [])}
                ): ObjectSelector(),
                vol.Optional(
                    CONF_ESCALATION_STEPS,
                    description={"suggested_value": list(current.get(CONF_ESCALATION_STEPS) or [])},
                ): ObjectSelector(),
                vol.Optional(
                    CONF_ESCALATION_POLICIES,
                    description={"suggested_value": dict(current.get(CONF_ESCALATION_POLICIES) or {})},
                ): ObjectSelector(),
                vol.Optional(
                    CONF_ON_CALL_CALENDAR, description={"suggested_value": current.get(CONF_ON_CALL_CALENDAR)}
                ): EntitySelector(EntitySelectorConfig(domain="calendar")),
            }
        )
        return self.async_show_form(step_id="extras", data_schema=schema, errors=errors)

    async def async_step_sources(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Each source's rule, as YAML (same fields as the panel's Sources tab), and the captured notifications."""
        errors: dict[str, str] = {}
        current = self.config_entry.options
        if user_input is not None:
            try:
                sources = await async_check_sources(self.hass, SOURCES_SCHEMA(user_input.get(CONF_SOURCES) or {}))
            except vol.Invalid:
                errors[CONF_SOURCES] = "invalid_sources"
            try:
                rules = CAPTURE_RULES_SCHEMA(user_input.get(CONF_CAPTURE_RULES) or [])
            except vol.Invalid:
                errors[CONF_CAPTURE_RULES] = "invalid_capture_rules"
            if not errors:
                data = {
                    **current,
                    CONF_SOURCES: sources,
                    CONF_CAPTURE_PERSISTENT: bool(user_input.get(CONF_CAPTURE_PERSISTENT)),
                    CONF_CAPTURE_REPAIRS: bool(user_input.get(CONF_CAPTURE_REPAIRS)),
                    CONF_CAPTURE_GRACE: int(user_input.get(CONF_CAPTURE_GRACE) or 0),
                    CONF_CAPTURE_DELAY: int(user_input.get(CONF_CAPTURE_DELAY) or 0),
                    CONF_CAPTURE_RULES: rules,
                }
                # Left at their default: kept out of the options.
                for key in (CONF_CAPTURE_GRACE, CONF_CAPTURE_DELAY, CONF_CAPTURE_RULES):
                    if not data[key]:
                        data.pop(key)
                return self.async_create_entry(data=data)
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_SOURCES, description={"suggested_value": dict(current.get(CONF_SOURCES) or {})}
                ): ObjectSelector(),
                vol.Required(
                    CONF_CAPTURE_PERSISTENT, default=bool(current.get(CONF_CAPTURE_PERSISTENT))
                ): BooleanSelector(),
                vol.Required(CONF_CAPTURE_REPAIRS, default=bool(current.get(CONF_CAPTURE_REPAIRS))): BooleanSelector(),
                vol.Required(CONF_CAPTURE_GRACE, default=int(current.get(CONF_CAPTURE_GRACE) or 0)): _minutes(0, 120),
                vol.Required(CONF_CAPTURE_DELAY, default=int(current.get(CONF_CAPTURE_DELAY) or 0)): _minutes(0, 1440),
                vol.Optional(
                    CONF_CAPTURE_RULES, description={"suggested_value": list(current.get(CONF_CAPTURE_RULES) or [])}
                ): ObjectSelector(),
            }
        )
        return self.async_show_form(step_id="sources", data_schema=schema, errors=errors)

    async def async_step_rules(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        current = {**default_options(), **self.config_entry.options}
        if user_input is not None:
            first, second = int(user_input.pop("escalation_first")), int(user_input.pop("escalation_second"))
            options = {
                **self.config_entry.options,
                **user_input,
                CONF_QUIET_START: parse_time(user_input[CONF_QUIET_START], DEFAULT_QUIET_START).strftime("%H:%M"),
                CONF_QUIET_END: parse_time(user_input[CONF_QUIET_END], DEFAULT_QUIET_END).strftime("%H:%M"),
                CONF_DIGEST_TIMES: sorted(
                    {parse_time(t, "08:00").strftime("%H:%M") for t in user_input[CONF_DIGEST_TIMES]}
                ),
                CONF_ESCALATION_MINUTES: [first, max(second, first)],
                CONF_DEDUP_MINUTES: int(user_input[CONF_DEDUP_MINUTES]),
                CONF_RETENTION_DAYS: int(user_input[CONF_RETENTION_DAYS]),
            }
            if not (user_input.get(CONF_SMS_SERVICE) or "").strip():
                options.pop(CONF_SMS_SERVICE, None)
            return self.async_create_entry(data=options)
        escalation = current[CONF_ESCALATION_MINUTES]
        schema = vol.Schema(
            {
                vol.Required(CONF_QUIET_ENABLED, default=current[CONF_QUIET_ENABLED]): BooleanSelector(),
                vol.Required(CONF_QUIET_START, default=current[CONF_QUIET_START]): TimeSelector(),
                vol.Required(CONF_QUIET_END, default=current[CONF_QUIET_END]): TimeSelector(),
                vol.Required(CONF_DEDUP_MINUTES, default=current[CONF_DEDUP_MINUTES]): _minutes(0, 1440),
                vol.Required(CONF_DIGEST_TIMES, default=list(current[CONF_DIGEST_TIMES])): SelectSelector(
                    SelectSelectorConfig(
                        options=[f"{h:02d}:00" for h in range(24)],
                        multiple=True,
                        custom_value=True,
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Required("escalation_first", default=int(escalation[0])): _minutes(1, 120),
                vol.Required("escalation_second", default=int(escalation[1])): _minutes(1, 240),
                vol.Optional(
                    CONF_SMS_SERVICE, description={"suggested_value": current.get(CONF_SMS_SERVICE)}
                ): TextSelector(),
                vol.Required(CONF_AWAY_MODE, default=current[CONF_AWAY_MODE]): BooleanSelector(),
                vol.Required(CONF_RETENTION_DAYS, default=current[CONF_RETENTION_DAYS]): NumberSelector(
                    NumberSelectorConfig(min=1, max=90, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="d")
                ),
            }
        )
        return self.async_show_form(step_id="rules", data_schema=schema)
