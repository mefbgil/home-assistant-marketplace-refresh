"""UI configuration flow for Marketplace Repository Refresh."""
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback

from .notifications import DEFAULT_ACTION, valid_action, valid_channel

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

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Configure optional notification delivery."""
        return MarketplaceRefreshOptionsFlow()


class MarketplaceRefreshOptionsFlow(config_entries.OptionsFlow):
    """Configure the Discord destination without storing credentials."""

    async def async_step_init(self, user_input=None):
        """Show and validate notification options."""
        options = self.config_entry.options
        defaults = {
            "discord_enabled": options.get("discord_enabled", False),
            "site_name": options.get("site_name", self.hass.config.location_name or "Home"),
            "notify_action": options.get("notify_action", DEFAULT_ACTION),
            "discord_channel_id": options.get("discord_channel_id", ""),
        }
        errors = {}
        if user_input is not None:
            defaults.update(user_input)
            for key in ("site_name", "notify_action", "discord_channel_id"):
                defaults[key] = defaults[key].strip()
            if defaults["discord_enabled"]:
                if not defaults["site_name"] or len(defaults["site_name"]) > 80:
                    errors["site_name"] = "invalid_site"
                action = defaults["notify_action"]
                if not valid_action(action):
                    errors["notify_action"] = "invalid_action"
                elif not self.hass.services.has_service("notify", action.split(".", 1)[1]):
                    errors["notify_action"] = "missing_action"
                if not valid_channel(defaults["discord_channel_id"]):
                    errors["discord_channel_id"] = "invalid_channel"
            if not errors:
                return self.async_create_entry(title="", data=defaults)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Required("discord_enabled", default=defaults["discord_enabled"]): bool,
                vol.Required("site_name", default=defaults["site_name"]): str,
                vol.Required("notify_action", default=defaults["notify_action"]): str,
                vol.Optional("discord_channel_id", default=defaults["discord_channel_id"]): str,
            }),
            errors=errors,
        )
