"""Manual refresh button; uses the same coordinator as the admin action."""
from homeassistant.components.button import ButtonEntity

from .entity import RefreshEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([RefreshButton(entry.runtime_data)])


class RefreshButton(RefreshEntity, ButtonEntity):
    _attr_icon = "mdi:refresh"

    def __init__(self, coordinator):
        super().__init__(coordinator, "refresh_now", "Refresh Now")

    async def async_press(self):
        await self.coordinator.async_refresh()
