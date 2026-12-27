"""Native scheduled Marketplace refresh integration."""
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.helpers.storage import Store

from .const import DOMAIN, SERVICE
from .coordinator import RefreshCoordinator

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = (Platform.BUTTON, Platform.SENSOR, Platform.BINARY_SENSOR)


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Keep existing installations opt-in to avoid duplicate legacy schedules."""
    if entry.version > 2:
        return False
    if entry.version == 1:
        options = dict(entry.options)
        options.setdefault("scheduled_enabled", False)
        hass.config_entries.async_update_entry(entry, version=2, options=options)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up the shared coordinator, service, entities and native timer."""
    coordinator = RefreshCoordinator(hass, entry)
    await coordinator.async_restore()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def refresh_service(call: ServiceCall):
        return await coordinator.async_refresh()

    async_register_admin_service(
        hass, DOMAIN, SERVICE, refresh_service,
        supports_response=SupportsResponse.OPTIONAL,
    )
    coordinator.async_start()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload platforms and stop the timer and any active refresh."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await entry.runtime_data.async_stop()
    hass.services.async_remove(DOMAIN, SERVICE)
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Delete the diagnostic snapshot when the integration is removed."""
    await Store(hass, 1, f"{DOMAIN}.{entry.entry_id}").async_remove()
