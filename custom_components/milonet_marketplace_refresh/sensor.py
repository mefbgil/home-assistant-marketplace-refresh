"""Diagnostic snapshots and daily schedule timestamps."""
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import EntityCategory

from .entity import RefreshEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    definitions = (
        ("last_refresh", "Last Refresh", SensorDeviceClass.TIMESTAMP),
        ("next_refresh", "Next Refresh", SensorDeviceClass.TIMESTAMP),
        ("installed", "Installed Repositories", None),
        ("refreshed", "Refreshed Repositories", None),
        ("failed", "Failed Repositories", None),
        ("skipped", "Skipped Repositories", None),
        ("status", "Refresh Status", None),
    )
    async_add_entities([
        RefreshSensor(coordinator, key, label, device_class)
        for key, label, device_class in definitions
    ])


class RefreshSensor(RefreshEntity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, key, label, device_class):
        super().__init__(coordinator, key, label)
        self.key = key
        self._attr_device_class = device_class

    @property
    def native_value(self):
        c = self.coordinator
        if self.key in ("last_refresh", "next_refresh"):
            return getattr(c, self.key)
        if self.key == "status":
            return "running" if c.running else c.status
        return c.stats.get(self.key)

    @property
    def extra_state_attributes(self):
        if self.key == "status":
            delivery = self.coordinator.stats.get("discord_notification")
            return {"discord_notification": delivery} if delivery else {}
        return None
