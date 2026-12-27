"""Live refresh-in-progress diagnostic."""
from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.const import EntityCategory

from .entity import RefreshEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([RefreshInProgress(entry.runtime_data)])


class RefreshInProgress(RefreshEntity, BinarySensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:sync"

    def __init__(self, coordinator):
        super().__init__(coordinator, "in_progress", "Refresh In Progress")

    @property
    def is_on(self):
        return self.coordinator.running
