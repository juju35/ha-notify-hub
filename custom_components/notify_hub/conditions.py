"""Conditions on a source's rule: Home Assistant conditions (state, numeric_state, time, zone, template, and/or/not…)
that decide, when a notification is sent, whether the rule's routing applies.

A source's rule may carry `conditions`, a list written as in an automation (every item must be true). While they are
true, the whole rule applies; while they are not, only its look does (name, icon, color, link, Android channel) and
the notification is routed by the hub's own rules. Templates get the notification as `notification` (title, message,
priority, source, topic).

A list that cannot be checked (an entity gone, a typo saved in YAML) counts as not met, with a warning in the log:
the hub's own rules are the safe side.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

import voluptuous as vol
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import condition
from homeassistant.helpers import config_validation as cv

_LOGGER = logging.getLogger(__name__)

# The fields a rule keeps whether its conditions are met or not.
LOOK_KEYS = ("name", "icon", "color", "url", "channel")


async def async_validate(hass: HomeAssistant, conditions: Any) -> list[dict[str, Any]]:
    """The conditions checked as Home Assistant checks an automation's; vol.Invalid when they are not valid. The list
    returned is the one written (kept as typed, shorthands included), not the expanded one."""
    if conditions in (None, "", []):
        return []
    if not isinstance(conditions, list):
        conditions = [conditions]
    try:
        await condition.async_validate_conditions_config(hass, cv.CONDITIONS_SCHEMA(conditions))
    except (vol.Invalid, HomeAssistantError) as err:
        raise vol.Invalid(f"conditions: {err}") from err
    return [dict(c) if isinstance(c, dict) else c for c in conditions]


class RuleConditions:
    """The checks of the sources' conditions, built once per list (rebuilt when it changes)."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._checks: dict[str, tuple[str, Callable[..., bool] | None]] = {}

    def clear(self) -> None:
        self._checks.clear()

    async def async_prepare(self, sources: dict[str, Any]) -> None:
        """Build the checks of every source's conditions ahead (met_now reads them without waiting)."""
        for key, rule in sources.items():
            if isinstance(rule, dict) and rule.get("conditions"):
                await self._check(key, _as_list(rule["conditions"]))

    def met_now(self, key: str, rule: dict[str, Any]) -> bool | None:
        """Whether the rule's conditions are true now, from the checks already built (async_prepare); None when its
        check is not built yet. Used where nothing can wait (a captured notification's delay)."""
        conditions = rule.get("conditions")
        if not conditions:
            return True
        cached = self._checks.get(key)
        if cached is None or cached[0] != _raw(_as_list(conditions)):
            return None
        return cached[1] is not None and _run(key, cached[1], {})

    async def _check(self, key: str, conditions: list[Any]) -> Callable[..., bool] | None:
        raw = _raw(conditions)
        cached = self._checks.get(key)
        if cached is not None and cached[0] == raw:
            return cached[1]
        try:
            valid = await condition.async_validate_conditions_config(self.hass, cv.CONDITIONS_SCHEMA(list(conditions)))
            check: Callable[..., bool] | None = await condition.async_conditions_from_config(
                self.hass, valid, _LOGGER, f"Notify Hub source {key}"
            )
        except (vol.Invalid, HomeAssistantError) as err:
            _LOGGER.warning("Notify Hub: the conditions of the source %s cannot be checked (%s)", key, err)
            check = None
        self._checks[key] = (raw, check)
        return check

    async def async_met(self, key: str, rule: dict[str, Any], entry: dict[str, Any]) -> bool:
        """Whether the rule's conditions are true now (a rule without any: always)."""
        conditions = rule.get("conditions")
        if not conditions:
            return True
        check = await self._check(key, _as_list(conditions))
        return check is not None and _run(key, check, entry)


def _as_list(conditions: Any) -> list[Any]:
    return list(conditions) if isinstance(conditions, list) else [conditions]


def _raw(conditions: list[Any]) -> str:
    return json.dumps(conditions, sort_keys=True, default=str)


def _run(key: str, check: Callable[..., bool], entry: dict[str, Any]) -> bool:
    """The check run with the notification as `notification` (empty fields when there is none yet)."""
    variables = {
        "notification": {
            "title": entry.get("title") or "",
            "message": entry.get("message") or "",
            "priority": entry.get("priority"),
            "source": entry.get("source") or "",
            "topic": entry.get("topic") or "",
        }
    }
    try:
        return bool(check(variables))
    except Exception:  # noqa: BLE001 — a template raising must not stop the notification
        _LOGGER.exception("Notify Hub: the conditions of the source %s failed", key)
        return False


def look_of(rule: dict[str, Any]) -> dict[str, Any]:
    """The part of a rule that applies even when its conditions are not met."""
    return {k: v for k, v in rule.items() if k in LOOK_KEYS}
