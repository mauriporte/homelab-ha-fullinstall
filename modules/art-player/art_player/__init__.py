"""A.R.T. Player: each tablet/phone/watch with a voice button is an HA device. With Joint Remote's
address and token (paired in code: you tap Allow on the device, nobody sees the token) it also gets «<device> · Voz» (answers and clips) and «<device> · Reacción» (its visual reaction)."""
from __future__ import annotations

import logging
import secrets
from datetime import timedelta

import aiohttp

import voluptuous as vol

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.network import get_url
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

DOMAIN = "art_player"
PORT = 8733  # Joint Remote's HA control, under /ha/
_LOGGER = logging.getLogger(__name__)


class ArtPlayer(DataUpdateCoordinator):
    """Joint Remote on one device: GET /ha/state every 10 s, POST /ha/<command> with its Bearer token."""

    def __init__(self, hass, entry) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=entry.title, update_interval=timedelta(seconds=10))
        self.base = f"http://{entry.data['host']}:{PORT}/ha"
        # X-HA-Base: Joint Remote resolves the manifest's /local/ paths against it (no HA address on the device)
        self._auth = self._headers(entry.data["token"])

    def _headers(self, token: str) -> dict:
        return {"Authorization": f"Bearer {token}", "X-HA-Base": get_url(self.hass, prefer_external=False)}

    async def _get_state(self, headers: dict):
        """(status, body): body only on 200; anything else that isn't 401 raises (→ UpdateFailed, never reauth)."""
        async with async_get_clientsession(self.hass).get(
                f"{self.base}/state", headers=headers, timeout=aiohttp.ClientTimeout(total=5)) as r:
            if r.status == 401:
                return 401, None
            r.raise_for_status()
            return r.status, await r.json()

    async def _async_update_data(self) -> dict:
        # Dual-boot PCs: each OS's Joint Remote paired with its
        # own token; "token" is the one in use, "token_alt" the other OS's. Reauth only when both are rejected.
        try:
            status, body = await self._get_state(self._auth)
            if status != 401:
                return body
            data = self.config_entry.data
            alt = data.get("token_alt")
            if alt:
                status, body = await self._get_state(self._headers(alt))
                if status != 401:
                    _LOGGER.info("%s: token rejected, using the other one", self.config_entry.title)
                    self.hass.config_entries.async_update_entry(
                        self.config_entry, data={**data, "token": alt, "token_alt": data["token"]})
                    self._auth = self._headers(alt)
                    return body
            raise ConfigEntryAuthFailed("token rejected")
        except ConfigEntryAuthFailed:
            raise
        except Exception as err:  # noqa: BLE001 - device asleep, away or booting: unavailable until it answers again
            raise UpdateFailed(str(err)) from err

    async def send(self, command: str, body: dict) -> None:
        async with async_get_clientsession(self.hass).post(
                f"{self.base}/{command}", json=body, headers=self._auth, timeout=aiohttp.ClientTimeout(total=8)) as r:
            r.raise_for_status()
        await self.async_request_refresh()


async def pair(hass, host: str, code: str) -> dict:
    """POST /ha/pair: Joint Remote shows «Allow Home Assistant? Code <code>»; on Allow the token comes back in this
    reply only, with our nonce (a reply without it is not ours)."""
    base = get_url(hass, prefer_external=False)
    nonce = secrets.token_hex(16)
    async with async_get_clientsession(hass).post(
            f"http://{host}:{PORT}/ha/pair", json={"nonce": nonce, "code": code, "name": "Home Assistant", "ha_base": base},
            headers={"X-HA-Base": base}, timeout=aiohttp.ClientTimeout(total=75)) as r:
        body = await r.json(content_type=None)
        if r.status != 200 or not body.get("token") or body.get("nonce") != nonce:
            raise PairError((body or {}).get("error") or f"http {r.status}")
        return body


class PairError(Exception):
    """denied | not armed | busy | receiver not running | unreachable."""


REACT = vol.Schema({vol.Required("entity_id"): cv.entity_ids, vol.Required("state"): vol.In(["thinking", "answering", "off"])})


async def async_setup(hass, config) -> bool:
    async def react(call) -> None:
        """art_player.react: Joint Remote's reaction overlay (0.55+) on the devices of these «· Voz» players."""
        from homeassistant.helpers import entity_registry as er
        reg = er.async_get(hass)
        for entity_id in call.data["entity_id"]:
            ent = reg.async_get(entity_id)
            entry = hass.config_entries.async_get_entry(ent.config_entry_id) if ent else None
            if entry is not None and entry.domain == DOMAIN and hasattr(entry, "runtime_data"):
                await entry.runtime_data.send("react", {"state": call.data["state"]})
    hass.services.async_register(DOMAIN, "react", react, schema=REACT)
    return True


def device_info(entry) -> dr.DeviceInfo:
    return dr.DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name=entry.title, manufacturer="A.R.T.",
                         model="Joint Remote" if entry.data.get("host") else "Voice button")


async def async_setup_entry(hass, entry) -> bool:
    dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, **device_info(entry).as_dict())
    if not (entry.data.get("host") and entry.data.get("token")):
        return True  # the device only (a watch, a web app): requests carry its device_id, nothing to control
    entry.runtime_data = ArtPlayer(hass, entry)
    await entry.runtime_data.async_refresh()  # an unreachable device still loads, as unavailable
    await hass.config_entries.async_forward_entry_setups(entry, ["media_player", "switch"])
    return True


async def async_unload_entry(hass, entry) -> bool:
    if getattr(entry, "runtime_data", None) is None:  # was set up device-only (also right after a first pairing)
        return True
    return await hass.config_entries.async_unload_platforms(entry, ["media_player", "switch"])
