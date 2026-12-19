"""The migration assistant: the automations and scripts that send to a phone directly, rewritten to go through the hub.

`async_scan` reads the automations and scripts written in the editor (`automations.yaml`, `scripts.yaml`) and lists
each step that calls a phone's notify action (`notify.mobile_app_…`), with the step the hub would use instead:
`notify.notify_hub`, the same message, title and data, and as `target` the person that phone belongs to. The phone's
own keys of `data` that the hub has a word for are turned into it: `priority: high` into the alert priority, a
critical sound into the critical priority (the other `push` keys kept), link buttons (`URI`) into the hub's link
buttons. A step the hub would change stays where it is, listed with the reason: `notify.notify` (it goes to the first
phone found; through the hub, its rules would pick the people), another channel than a phone, a phone no person
owns, buttons that fire an event (`actions` other than links), an action written as a template. A file that cannot be
read (a `!secret` in it, a YAML error) is named, not taken as empty.

`async_apply` rewrites the steps picked — each one checked to be still the one listed — after a copy of the file
(`automations.yaml.notify_hub-<time>.bak`), then reloads the automations or the scripts. Automations written
elsewhere (packages, `!include` of other files) are not read.
"""

from __future__ import annotations

import copy
import hashlib
import json
import logging
import os
import shutil
from collections.abc import Iterator
from typing import TYPE_CHECKING, Any

from homeassistant.config import AUTOMATION_CONFIG_PATH, SCRIPT_CONFIG_PATH
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util
from homeassistant.util.yaml import dump, load_yaml

if TYPE_CHECKING:
    from .hub import NotifyHub

_LOGGER = logging.getLogger(__name__)

HUB_ACTION = "notify.notify_hub"
# The keys under which an action holds other actions; conditions, triggers and data are not walked into.
_SKIP = frozenset({"conditions", "condition", "triggers", "trigger", "data", "target", "variables", "data_template"})
# Why a step is not rewritten (the panel says it in the user's language).
REASON_CHANNEL = "channel"  # not a phone: the hub would change who gets it
REASON_NO_PERSON = "no_person"  # a phone no person owns
REASON_BUTTONS = "buttons"  # buttons that fire an event
REASON_TEMPLATE = "template"  # the action or its target is a template
REASON_CHANGED = "changed"  # the file changed since the scan (apply)
REASON_DEFAULT = "default"  # notify.notify: to the first phone found; through the hub, its rules pick the people

FILES = {"automation": AUTOMATION_CONFIG_PATH, "script": SCRIPT_CONFIG_PATH}


def _hash(step: dict[str, Any]) -> str:
    return hashlib.sha1(json.dumps(step, sort_keys=True, default=str).encode(), usedforsecurity=False).hexdigest()[:12]


def _walk(node: Any, path: tuple[Any, ...] = ()) -> Iterator[tuple[tuple[Any, ...], dict[str, Any]]]:
    """Every step with an action, at any depth (choose, if/then/else, parallel, repeat, sequence…), with its path."""
    if isinstance(node, list):
        for index, item in enumerate(node):
            yield from _walk(item, (*path, index))
        return
    if not isinstance(node, dict):
        return
    name = node.get("action", node.get("service"))
    if isinstance(name, str):
        yield path, node
    for key, value in node.items():
        if key in _SKIP or isinstance(value, str):
            continue
        yield from _walk(value, (*path, key))


def _at(node: Any, path: tuple[Any, ...]) -> Any:
    for part in path:
        node = node[part]
    return node


def _configs(kind: str, data: Any) -> Iterator[tuple[str, str, Any, tuple[Any, ...]]]:
    """(id, name, its actions, their path in the file) of each automation or script of a file."""
    if kind == "automation" and isinstance(data, list):
        for index, item in enumerate(data):
            if not isinstance(item, dict):
                continue
            key = "actions" if "actions" in item else "action"
            yield (
                str(item.get("id") or index),
                str(item.get("alias") or item.get("id") or index),
                item.get(key),
                (
                    index,
                    key,
                ),
            )
    elif kind == "script" and isinstance(data, dict):
        for script_id, item in data.items():
            if isinstance(item, dict):
                yield str(script_id), str(item.get("alias") or script_id), item.get("sequence"), (script_id, "sequence")


def _owner(hub: NotifyHub, channel: str) -> dict[str, Any] | None:
    return next((p for p in hub.people() if channel in p["channels"]), None)


def proposal(hub: NotifyHub, step: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    """The step rewritten for the hub, else None and the reason; (None, None) for a step that is not a phone's."""
    name = str(step.get("action", step.get("service")))
    if not name.startswith("notify.") or name in (HUB_ACTION, "notify.persistent_notification"):
        return None, None
    service = name.partition(".")[2]
    if service == "send_message":
        return None, None  # the notify entities: message and title only, already plain
    if "{{" in name or "{%" in name:
        return None, REASON_TEMPLATE
    data = copy.deepcopy(step.get("data") or step.get("data_template") or {})
    if not isinstance(data, dict):
        return None, REASON_TEMPLATE
    if service == "notify":
        return None, REASON_DEFAULT
    if not service.startswith("mobile_app_"):
        return None, REASON_CHANNEL
    owner = _owner(hub, name)
    if owner is None:
        return None, REASON_NO_PERSON
    target = [owner["entity_id"]]
    inner = data.get("data")
    if inner is not None and not isinstance(inner, dict):
        return None, REASON_TEMPLATE
    inner = dict(inner or {})
    priority = _priority(inner)
    buttons = inner.pop("actions", None)
    if buttons is not None:
        links = _links(buttons)
        if links is None:
            return None, REASON_BUTTONS
        inner["actions"] = links
    if priority:
        inner["priority"] = priority
    # The step's other keys stay: alias, enabled, continue_on_error…
    kept = {k: v for k, v in step.items() if k not in ("action", "service", "data", "data_template", "target")}
    out: dict[str, Any] = {"action": HUB_ACTION, **kept}
    new_data = {k: v for k, v in data.items() if k not in ("data", "target")}
    if target:
        new_data["target"] = target
    if inner:
        new_data["data"] = inner
    out["data"] = new_data
    return out, None


def _priority(inner: dict[str, Any]) -> str | None:
    """The hub's priority from the phone's keys (taken out of `data`): a critical sound, `priority: high`."""
    push = inner.get("push")
    critical = isinstance(push, dict) and (
        push.get("interruption-level") == "critical"
        or (isinstance(push.get("sound"), dict) and push["sound"].get("critical") in (1, True, "1"))
    )
    if critical or inner.get("channel") == "alarm_stream":
        # The hub sets the critical sound itself; the other `push` keys (badge, category…) stay.
        if isinstance(push, dict):
            rest = {k: v for k, v in push.items() if k not in ("sound", "interruption-level")}
            if rest:
                inner["push"] = rest
            else:
                inner.pop("push")
        for key in ("ttl", "priority", "channel"):
            inner.pop(key, None)
        return "critical"
    if str(inner.get("priority") or "").lower() == "high":
        inner.pop("priority")
        inner.pop("ttl", None)
        return "alert"
    if "priority" in inner:
        inner.pop("priority")  # the phone's normal/low: the hub's info
    return None


def _links(buttons: Any) -> list[dict[str, str]] | None:
    """The phone's link buttons as the hub's; None when one of them fires an event instead."""
    if not isinstance(buttons, list):
        return None
    out = []
    for button in buttons:
        if not isinstance(button, dict) or button.get("action") != "URI" or not button.get("uri"):
            return None
        out.append({"title": str(button.get("title") or button["uri"]), "uri": str(button["uri"])})
    return out


class Unreadable(HomeAssistantError):
    """A file of automations or scripts that cannot be read (a `!secret` in it, a YAML error)."""


def _load(hass: HomeAssistant, kind: str) -> Any:
    """The file's content; None when there is no such file; Unreadable when it cannot be read."""
    path = hass.config.path(FILES[kind])
    if not os.path.exists(path):
        return None
    try:
        return load_yaml(path)
    except HomeAssistantError as err:
        _LOGGER.warning("Notify Hub: %s could not be read (%s)", path, err)
        raise Unreadable(FILES[kind]) from err


def _yaml(step: dict[str, Any]) -> str:
    return dump(step).strip()


async def async_scan(hub: NotifyHub) -> dict[str, Any]:
    """The steps found, each with its rewrite (or the reason it has none)."""
    hass = hub.hass
    items: list[dict[str, Any]] = []
    unreadable: list[str] = []
    for kind in FILES:
        try:
            data = await hass.async_add_executor_job(_load, hass, kind)
        except Unreadable:
            unreadable.append(FILES[kind])
            continue
        for config_id, alias, actions, base in _configs(kind, data):
            for path, step in _walk(actions):
                after, reason = proposal(hub, step)
                if after is None and reason is None:
                    continue
                items.append(
                    {
                        "id": f"{kind}:{config_id}:{'/'.join(map(str, path))}:{_hash(step)}",
                        "kind": kind,
                        "config_id": config_id,
                        "alias": alias,
                        "entity_id": _entity(hass, kind, config_id),
                        "before": _yaml(step),
                        "after": _yaml(after) if after else None,
                        "reason": reason,
                        "_path": (*base, *path),
                    }
                )
    return {"items": [{k: v for k, v in i.items() if not k.startswith("_")} for i in items], "unreadable": unreadable}


def _entity(hass: HomeAssistant, kind: str, config_id: str) -> str | None:
    if kind == "script":
        return f"script.{config_id}"
    for state in hass.states.async_all("automation"):
        if str(state.attributes.get("id")) == config_id:
            return state.entity_id
    return None


def _write(hass: HomeAssistant, kind: str, data: Any) -> str:
    """The file copied aside, then written; the copy's name returned."""
    path = hass.config.path(FILES[kind])
    stamp = dt_util.now().strftime("%Y%m%d-%H%M%S")
    backup = f"{path}.notify_hub-{stamp}.bak"
    count = 1
    while os.path.exists(backup):  # a second rewrite within the same second keeps the first copy
        count += 1
        backup = f"{path}.notify_hub-{stamp}-{count}.bak"
    shutil.copy2(path, backup)
    text = dump(data)
    tmp = f"{path}.notify_hub.tmp"
    with open(tmp, "w", encoding="utf-8") as file:
        file.write(text)
    os.replace(tmp, path)
    return os.path.basename(backup)


async def async_apply(hub: NotifyHub, ids: list[str]) -> dict[str, Any]:
    """Rewrite the steps picked; each one is found again by its place and must be unchanged since the scan."""
    hass = hub.hass
    wanted = set(ids)
    applied: list[str] = []
    skipped: list[dict[str, str]] = []
    backups: list[str] = []
    for kind in FILES:
        if not any(i.startswith(f"{kind}:") for i in wanted):
            continue
        data = await hass.async_add_executor_job(_load, hass, kind)
        changed = False
        for config_id, _alias, actions, base in _configs(kind, data):
            for path, step in list(_walk(actions)):
                item_id = f"{kind}:{config_id}:{'/'.join(map(str, path))}:{_hash(step)}"
                if item_id not in wanted:
                    continue
                after, reason = proposal(hub, step)
                if after is None:
                    skipped.append({"id": item_id, "reason": reason or REASON_CHANNEL})
                    continue
                parent = _at(data, (*base, *path[:-1])) if path else None
                if parent is None:
                    # The actions themselves are one step (a dict, not a list).
                    _at(data, base[:-1])[base[-1]] = after
                else:
                    parent[path[-1]] = after
                applied.append(item_id)
                changed = True
        for item_id in wanted:
            if item_id.startswith(f"{kind}:") and item_id not in applied and all(s["id"] != item_id for s in skipped):
                skipped.append({"id": item_id, "reason": REASON_CHANGED})
        if changed:
            backups.append(await hass.async_add_executor_job(_write, hass, kind, data))
            await hass.services.async_call(kind, "reload", blocking=True)
    return {"applied": applied, "skipped": skipped, "backups": backups}
