"""One entry per device: its name and Joint Remote's address (empty = device only). With an address, HA pairs:
Joint Remote shows «Allow Home Assistant?» and, on Allow, returns its token to HA only (nobody types or sees it)."""
import secrets

import voluptuous as vol

from homeassistant import config_entries

from . import DOMAIN, PairError, pair


class ArtPlayerFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._data: dict = {}
        self._task = None
        self._error = ""
        self._code = ""

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            await self.async_set_unique_id(user_input["name"].strip().lower())
            self._abort_if_unique_id_configured()
            self._data = {"name": user_input["name"].strip(), "host": user_input.get("host", "").strip(),
                          "token": "", "can_play": user_input.get("can_play", True)}
            return await self.async_step_pair() if self._data["host"] else self._finish()
        return self.async_show_form(step_id="user", data_schema=vol.Schema({
            vol.Required("name"): str,
            vol.Optional("host", default=""): str,
            vol.Optional("can_play", default=True): bool,
        }))

    async def async_step_reconfigure(self, user_input=None):
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            self._data = {**entry.data, **user_input, "host": user_input.get("host", "").strip()}
            if self._data["host"] != entry.data.get("host", ""):
                self._data["token_alt"] = ""  # another device: the other OS's token is no use there
            if not self._data["host"]:
                self._data["token"] = ""
                return self._finish()
            return await self.async_step_pair()
        return self.async_show_form(step_id="reconfigure", data_schema=vol.Schema({
            vol.Optional("host", default=entry.data.get("host", "")): str,
            vol.Optional("can_play", default=entry.data.get("can_play", True)): bool,
        }))

    async def async_step_reauth(self, entry_data):
        self._data = dict(entry_data)
        # both tokens were rejected: the one in use moves to the alt slot, the new pairing takes "token";
        # never keep the alt, it may be the dead one
        self._data["token_alt"] = self._data.get("token", "")
        return await self.async_step_pair()

    async def async_step_pair(self, user_input=None):
        if self._task is None:
            self._code = f"{secrets.randbelow(10000):04d}"  # shown here and on the device: you check they match
            self._task = self.hass.async_create_task(self._pair())
        if not self._task.done():
            return self.async_show_progress(step_id="pair", progress_action="allow", progress_task=self._task,
                                            description_placeholders={"device": self._data["name"], "code": self._code})
        ok, self._task = self._task.result(), None
        return self.async_show_progress_done(next_step_id="paired" if ok else "failed")

    async def _pair(self) -> bool:
        try:
            self._data["token"] = (await pair(self.hass, self._data["host"], self._code))["token"]
            return True
        except PairError as err:
            self._error = str(err)
        except Exception:  # noqa: BLE001 - off, asleep or wrong address
            self._error = "unreachable"
        return False

    async def async_step_paired(self, user_input=None):
        return self._finish()

    async def async_step_failed(self, user_input=None):
        if user_input is not None:  # «Try again»
            return await self.async_step_pair()
        return self.async_show_form(step_id="failed", data_schema=vol.Schema({}),
                                    description_placeholders={"error": self._error, "device": self._data["name"]})

    def _finish(self):
        if self.source == config_entries.SOURCE_RECONFIGURE:
            return self.async_update_reload_and_abort(self._get_reconfigure_entry(), data=self._data)
        if self.source == config_entries.SOURCE_REAUTH:
            return self.async_update_reload_and_abort(self._get_reauth_entry(), data=self._data)
        return self.async_create_entry(title=self._data["name"], data=self._data)
