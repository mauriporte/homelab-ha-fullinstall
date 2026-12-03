"""A.R.T. Player: each tablet/phone/watch with a voice button is an HA device. With Joint Remote's
address and token it also gets «<device> · Voz» (answers and clips) and «<device> · Reacción» (its visual reaction)."""
from __future__ import annotations

import logging
from datetime import timedelta

import aiohttp

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.network import get_url
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

DOMAIN = "art_player"
PORT = 8733  # Joint Remote's HA control, under /ha/
_LOGGER = logging.getLogger(__name__)


class ArtPlayer(DataUpdateCoordinator):
    """Joint Remote on one device: GET /ha/state every 10 s, POST /ha/<command> with its Bearer token."""

    def __init__(self, hass, entry) -> None:
        super().__init__(hass, _LOGGER, name=entry.title, update_interval=timedelta(seconds=10))
        self.base = f"http://{entry.data['host']}:{PORT}/ha"
        # X-HA-Base: Joint Remote resolves the manifest's /local/ paths against it (no HA address on the device)
        self._auth = {"Authorization": f"Bearer {entry.data['token']}", "X-HA-Base": get_url(hass, prefer_external=False)}

    async def _async_update_data(self) -> dict:
        try:
            async with async_get_clientsession(self.hass).get(
                    f"{self.base}/state", headers=self._auth, timeout=aiohttp.ClientTimeout(total=5)) as r:
                r.raise_for_status()
                return await r.json()
        except Exception as err:  # noqa: BLE001 - device asleep or away: unavailable until it answers again
            raise UpdateFailed(str(err)) from err

    async def send(self, command: str, body: dict) -> None:
        async with async_get_clientsession(self.hass).post(
                f"{self.base}/{command}", json=body, headers=self._auth, timeout=aiohttp.ClientTimeout(total=8)) as r:
            r.raise_for_status()
        await self.async_request_refresh()


def device_info(entry) -> dr.DeviceInfo:
    return dr.DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name=entry.title, manufacturer="A.R.T.",
                         model="Joint Remote" if entry.data.get("host") else "Voice button")


async def async_setup_entry(hass, entry) -> bool:
    dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, **device_info(entry).as_dict())
    if not (entry.data.get("host") and entry.data.get("token")):
        return True  # the device only (a watch or a web app): requests carry its device_id, nothing to control
    entry.runtime_data = ArtPlayer(hass, entry)
    await entry.runtime_data.async_refresh()  # an unreachable device still loads, as unavailable
    await hass.config_entries.async_forward_entry_setups(entry, ["media_player", "switch"])
    return True


async def async_unload_entry(hass, entry) -> bool:
    if not (entry.data.get("host") and entry.data.get("token")):
        return True
    return await hass.config_entries.async_unload_platforms(entry, ["media_player", "switch"])
