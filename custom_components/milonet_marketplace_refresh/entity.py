"""Shared native entity behavior."""
from homeassistant.helpers.entity import Entity

class RefreshEntity(Entity):
    _attr_should_poll = False
    _attr_has_entity_name = False

    def __init__(self, coordinator, key, label):
        self.coordinator = coordinator
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{key}"
        self._attr_name = f"Marketplace Repository Refresh {label}"

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(
            self.coordinator.async_add_listener(self.async_write_ha_state)
        )
