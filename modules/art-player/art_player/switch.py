"""«<device> · Reacción»: Joint Remote's visual reaction on that device (default on)."""
from homeassistant.components.switch import SwitchEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import device_info


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_add_entities([ArtReaccion(entry)])


class ArtReaccion(CoordinatorEntity, SwitchEntity):
    _attr_icon = "mdi:movie-open-play"

    def __init__(self, entry) -> None:
        super().__init__(entry.runtime_data)
        self._attr_name = f"{entry.title} · Reacción"
        self._attr_unique_id = f"{entry.entry_id}_reaccion"
        self._attr_device_info = device_info(entry)

    @property
    def is_on(self):
        return (self.coordinator.data or {}).get("reaction")

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.send("reaction", {"on": True})

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.send("reaction", {"on": False})
