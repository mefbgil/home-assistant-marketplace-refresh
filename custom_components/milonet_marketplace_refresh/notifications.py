"""Optional compact Discord summary via an existing HA notify action."""
import logging
import re

from .const import DEFAULT_ACTION, discord_mode

_LOGGER = logging.getLogger(__name__)


def valid_action(action):
    """Only permit a legacy notify-domain action."""
    return bool(re.fullmatch(r"notify\.[a-z0-9_]+", action))


def valid_channel(channel):
    """Discord channel IDs are numeric snowflakes, stored as strings."""
    return bool(re.fullmatch(r"[0-9]{1,20}", channel))


def compact_message(site, report):
    """Keep success on one line and bound failure details."""
    site = " ".join(site.split())[:80] or "Home"
    # Prevent user-supplied labels from creating mentions or breaking bold.
    site = site.replace("@", "@\u200b").replace("*", "\\*").replace("_", "\\_")
    failures = report["failed"]
    icon = "✅" if report["status"] == "ok" else "⚠️"
    installed = report["installed"]
    total = installed if installed is not None else "?"
    message = (
        f"{icon} **{site} · Marketplace** — "
        f"{len(report['refreshed'])}/{total} refreshed | "
        f"{len(failures)} failed | {len(report['skipped'])} skipped"
    )
    if failures:
        names = [
            " ".join(str(item.get("repository", "Unknown")).split())[:100]
            .replace("@", "@\u200b")
            for item in failures[:5]
        ]
        message += "\nFailed: " + ", ".join(names)
        if len(failures) > 5:
            message += f" (+{len(failures) - 5} more)"
    return message


async def async_send_summary(hass, options, report):
    """Send only when enabled; delivery failures do not alter refresh status."""
    mode = discord_mode(options)
    if mode == "off" or (mode == "failures" and report["status"] == "ok"):
        return
    action = options.get("notify_action", DEFAULT_ACTION)
    channel = options.get("discord_channel_id", "")
    site = options.get("site_name") or hass.config.location_name or "Home"
    try:
        if not valid_action(action) or not valid_channel(channel):
            raise ValueError("Invalid Discord notification action or channel ID")
        await hass.services.async_call(
            "notify", action.split(".", 1)[1],
            {"target": channel, "message": compact_message(site, report)},
            blocking=True,
        )
    except Exception:
        _LOGGER.warning("Marketplace refresh Discord notification failed", exc_info=True)
        report["discord_notification"] = "failed"
    else:
        report["discord_notification"] = "sent"
