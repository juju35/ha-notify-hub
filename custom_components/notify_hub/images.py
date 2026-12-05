"""The camera snapshots of the notifications: kept in .storage/notify_hub_images/ (not under www/, which anyone can
open without signing in) and served at /api/notify_hub/image/<id>.jpg to signed-in users only. The Companion apps
sign their requests to Home Assistant by themselves; the panel and the card ask for a signed path (auth/sign_path)."""

from __future__ import annotations

import re
import shutil
from http import HTTPStatus
from pathlib import Path

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .const import DOMAIN

IMAGE_URL = f"/api/{DOMAIN}/image"
IMAGE_FOLDER = f"{DOMAIN}_images"  # under .storage/
_NAME = re.compile(r"^[0-9a-f]{12}\.jpg$")


async def camera_picture(hass: HomeAssistant, entity_id: str) -> bytes:
    """The camera's picture now (camera imported only when a notification asks for a snapshot)."""
    from homeassistant.components.camera import async_get_image  # noqa: PLC0415

    return (await async_get_image(hass, entity_id)).content


def image_folder(hass: HomeAssistant) -> Path:
    return Path(hass.config.path(".storage", IMAGE_FOLDER))


def image_path(hass: HomeAssistant, entry_id: str) -> Path:
    return image_folder(hass) / f"{entry_id}.jpg"


async def async_remove_images(hass: HomeAssistant) -> None:
    """The integration removed: its snapshots go with it."""
    folder = image_folder(hass)
    await hass.async_add_executor_job(lambda: shutil.rmtree(folder, ignore_errors=True))


def image_url(entry_id: str) -> str:
    return f"{IMAGE_URL}/{entry_id}.jpg"


def is_snapshot(url: str | None) -> bool:
    return str(url or "").startswith(f"{IMAGE_URL}/")


class NotifyHubImageView(HomeAssistantView):
    """A snapshot, for a signed-in user (or a signed path)."""

    url = f"{IMAGE_URL}/{{name}}"
    name = f"api:{DOMAIN}:image"
    requires_auth = True

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass

    async def get(self, _request: web.Request, name: str) -> web.StreamResponse:
        if not _NAME.match(name):
            return web.Response(status=HTTPStatus.NOT_FOUND)
        path = image_path(self.hass, name.removesuffix(".jpg"))
        if not await self.hass.async_add_executor_job(path.is_file):
            return web.Response(status=HTTPStatus.NOT_FOUND)
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=86400"})
