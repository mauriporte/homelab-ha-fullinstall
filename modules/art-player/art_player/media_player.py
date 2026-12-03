"""«<device> · Voz»: answers (tts.speak), stored clips (media id clip:<id>[:<lang>]), stop and volume, via Joint Remote."""
from homeassistant.components import media_source
from homeassistant.components.media_player import (MediaPlayerEntity, MediaPlayerEntityFeature, MediaPlayerState,
                                                    async_process_play_media_url)
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import device_info


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_add_entities([ArtVoz(entry)])


class ArtVoz(CoordinatorEntity, MediaPlayerEntity):
    _attr_supported_features = (MediaPlayerEntityFeature.PLAY_MEDIA | MediaPlayerEntityFeature.STOP
                                | MediaPlayerEntityFeature.VOLUME_SET | MediaPlayerEntityFeature.BROWSE_MEDIA)

    def __init__(self, entry) -> None:
        super().__init__(entry.runtime_data)
        self._attr_name = f"{entry.title} · Voz"  # the name «Responde por» lists
        self._attr_unique_id = f"{entry.entry_id}_voz"
        self._attr_device_info = device_info(entry)

    @property
    def state(self):
        return MediaPlayerState.PLAYING if (self.coordinator.data or {}).get("playing") else MediaPlayerState.IDLE

    @property
    def volume_level(self):
        return (self.coordinator.data or {}).get("volume")

    async def async_play_media(self, media_type, media_id, **kwargs) -> None:
        if media_id.startswith("clip:"):
            _, cid, *lang = media_id.split(":")
            await self.coordinator.send("clip", {"id": cid, **({"lang": lang[0]} if lang else {})})
            return
        if media_source.is_media_source_id(media_id):
            media_id = (await media_source.async_resolve_media(self.hass, media_id, self.entity_id)).url
        await self.coordinator.send("play", {"url": async_process_play_media_url(self.hass, media_id)})

    async def async_media_stop(self) -> None:
        await self.coordinator.send("stop", {})

    async def async_set_volume_level(self, volume: float) -> None:
        await self.coordinator.send("volume", {"level": round(volume, 2)})

    async def async_browse_media(self, media_content_type=None, media_content_id=None):
        return await media_source.async_browse_media(self.hass, media_content_id)
