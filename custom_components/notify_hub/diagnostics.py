"""Diagnostics: the options and the last notifications, without their texts nor the names of the people."""

from __future__ import annotations

import re
from typing import Any

from homeassistant.components.diagnostics import REDACTED
from homeassistant.core import HomeAssistant

from .const import CONF_ESCALATION_POLICIES, CONF_SOURCES
from .hub import NotifyHub

# The entities and services named after someone or their phone; the settings that hold free text.
NAMED = re.compile(
    r"\b(person|notify|calendar|device_tracker|media_player|assist_satellite|binary_sensor|sensor|input_boolean|schedule)"
    r"\.([a-z0-9_]+)"
)
TEXTS = {"name"}


class _Aliases:
    """Numbers in place of the names, the same one for the same entity: the settings can still be followed."""

    def __init__(self) -> None:
        self._known: dict[str, str] = {}

    def _alias(self, match: re.Match[str]) -> str:
        domain = match[1]
        count = sum(known.startswith(f"{domain}.") for known in self._known)
        return self._known.setdefault(match[0], f"{domain}.{count + 1}")

    def hide(self, value: Any) -> Any:
        if isinstance(value, str):
            return NAMED.sub(self._alias, value)
        if isinstance(value, list | tuple):
            return [self.hide(item) for item in value]
        if isinstance(value, dict):
            return {self.hide(k): REDACTED if k in TEXTS and v else self.hide(v) for k, v in value.items()}
        return value


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry) -> dict[str, Any]:
    hub: NotifyHub = entry.runtime_data
    aliases = _Aliases()
    ids = {p["name"]: p["entity_id"] for p in hub.people()}
    # The names the user gave to the sources
    named = {rule.get("name") for rule in (entry.options.get(CONF_SOURCES) or {}).values()}
    options = dict(entry.options)
    if policies := options.get(CONF_ESCALATION_POLICIES):
        # Their names are free text too
        options[CONF_ESCALATION_POLICIES] = {f"policy {n}": steps for n, steps in enumerate(policies.values(), 1)}
    diagnostics = {
        "options": options,
        "counts": hub.counts(),
        "people": [
            {k: p[k] for k in ("entity_id", "home", "channels", "custom", "excluded", "presence")} for p in hub.people()
        ],
        "journal": [
            {
                **{k: e.get(k) for k in ("time", "priority", "status", "stage")},
                "source": REDACTED if e.get("source") in named else e.get("source"),
                "people": [ids.get(name, REDACTED) for name in e.get("people") or []],
            }
            for e in hub.journal[:50]
        ],
    }
    return aliases.hide(diagnostics)
