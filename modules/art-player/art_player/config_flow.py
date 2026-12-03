"""One entry per device: name, Joint Remote's address and token (both empty = device only), whether it plays answers."""
import voluptuous as vol

from homeassistant import config_entries

from . import DOMAIN

SCHEMA = vol.Schema({
    vol.Required("name"): str,
    vol.Optional("host", default=""): str,
    vol.Optional("token", default=""): str,
    vol.Optional("can_play", default=True): bool,
})


class ArtPlayerFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            await self.async_set_unique_id(user_input["name"].strip().lower())
            self._abort_if_unique_id_configured()
            data = {**user_input, "name": user_input["name"].strip(), "host": user_input["host"].strip()}
            return self.async_create_entry(title=data["name"], data=data)
        return self.async_show_form(step_id="user", data_schema=SCHEMA)

    async def async_step_reconfigure(self, user_input=None):
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            return self.async_update_reload_and_abort(entry, data={**entry.data, **user_input})
        schema = vol.Schema({
            vol.Optional("host", default=entry.data.get("host", "")): str,
            vol.Optional("token", default=""): str,  # never shown back
            vol.Optional("can_play", default=entry.data.get("can_play", True)): bool,
        })
        return self.async_show_form(step_id="reconfigure", data_schema=schema)
