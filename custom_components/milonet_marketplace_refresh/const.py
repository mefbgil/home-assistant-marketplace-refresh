"""Configuration defaults and compatibility helpers."""
DOMAIN = "milonet_marketplace_refresh"
SERVICE = "refresh"
NOTICE = DOMAIN + "_failure"
DEFAULT_ACTION = "notify.discord_chat"
DEFAULT_TIME = "05:00:00"
DEFAULT_THROTTLE = 3
DISCORD_MODES = ("off", "failures", "all")


def discord_mode(options):
    """Retain the meaning of the v0.2 boolean option."""
    return options.get("discord_mode", "all" if options.get("discord_enabled") else "off")
