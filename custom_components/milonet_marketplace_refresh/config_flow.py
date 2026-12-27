"""UI configuration flow for native scheduling and notifications."""
from datetime import time

import probatio

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector, NumberSelectorConfig, NumberSelectorMode,
    SelectSelector, SelectSelectorConfig, SelectSelectorMode, TimeSelector,
)

from .const import DEFAULT_ACTION, DEFAULT_THROTTLE, DEFAULT_TIME, DOMAIN, discord_mode
from .notifications import valid_action, valid_channel


class MarketplaceRefreshConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 2

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(title="Marketplace Repository Refresh", data={},
                                           options={"scheduled_enabled": True})
        return self.async_show_form(step_id="user")

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return MarketplaceRefreshOptionsFlow()


class MarketplaceRefreshOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        options = self.config_entry.options
        defaults = {
            "scheduled_enabled": options.get("scheduled_enabled", True),
            "refresh_time": options.get("refresh_time", DEFAULT_TIME),
            "throttle_seconds": options.get("throttle_seconds", DEFAULT_THROTTLE),
            "discord_mode": discord_mode(options),
            "site_name": options.get("site_name", self.hass.config.location_name or "Home"),
            "notify_action": options.get("notify_action", DEFAULT_ACTION),
            "discord_channel_id": options.get("discord_channel_id", ""),
        }
        errors = {}
        if user_input is not None:
            defaults.update(user_input)
            for key in ("site_name", "notify_action", "discord_channel_id"):
                defaults[key] = defaults[key].strip()
            try:
                selected_time = time.fromisoformat(defaults["refresh_time"])
                if selected_time.tzinfo is not None or selected_time.microsecond:
                    raise ValueError
                defaults["refresh_time"] = selected_time.isoformat()
            except (ValueError, TypeError):
                errors["refresh_time"] = "invalid_time"
            throttle = defaults["throttle_seconds"]
            if not 1 <= throttle <= 60 or int(throttle) != throttle:
                errors["throttle_seconds"] = "invalid_throttle"
            else:
                defaults["throttle_seconds"] = int(throttle)
            if defaults["discord_mode"] != "off":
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
                # Preserve the old boolean for compatibility with v0.2's options.
                defaults["discord_enabled"] = defaults["discord_mode"] != "off"
                return self.async_create_entry(title="", data=defaults)

        return self.async_show_form(
            step_id="init",
            data_schema=probatio.Schema({
                probatio.Required("scheduled_enabled", default=defaults["scheduled_enabled"]): bool,
                probatio.Required("refresh_time", default=defaults["refresh_time"]): TimeSelector(),
                probatio.Required("throttle_seconds", default=defaults["throttle_seconds"]):
                    NumberSelector(NumberSelectorConfig(min=1, max=60, step=1,
                                                         mode=NumberSelectorMode.BOX)),
                probatio.Required("discord_mode", default=defaults["discord_mode"]):
                    SelectSelector(SelectSelectorConfig(
                        options=["off", "failures", "all"],
                        mode=SelectSelectorMode.DROPDOWN,
                        translation_key="discord_mode",
                    )),
                probatio.Required("site_name", default=defaults["site_name"]): str,
                probatio.Required("notify_action", default=defaults["notify_action"]): str,
                probatio.Optional("discord_channel_id", default=defaults["discord_channel_id"]): str,
            }),
            errors=errors,
        )
