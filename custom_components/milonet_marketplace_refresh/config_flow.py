"""UI configuration flow for Marketplace Repository Refresh."""
from homeassistant import config_entries

DOMAIN = "milonet_marketplace_refresh"


class MarketplaceRefreshConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure one local refresh service."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Confirm the installation; no credentials or configuration needed."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(title="Marketplace Repository Refresh", data={})
        return self.async_show_form(step_id="user")
