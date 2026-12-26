"""Register a local, refresh-only action for Home Assistant Marketplace."""
import asyncio
import logging

from homeassistant.components.marketplace.exceptions import (
    GitHubAnonymousRateLimitError,
    GitHubRateLimitError,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service

from .notifications import async_send_summary

DOMAIN = "milonet_marketplace_refresh"
SERVICE = "refresh"
NOTICE = DOMAIN + "_failure"
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
_LOGGER = logging.getLogger(__name__)


async def refresh_installed(hass):
    """Use the same refresh and persistence operations as Core's Marketplace UI."""
    report = {"installed": 0, "refreshed": [], "failed": [], "skipped": []}
    entries = hass.config_entries.async_loaded_entries("marketplace")
    if len(entries) != 1:
        report["failed"].append({"repository": "Marketplace",
                                 "error": "Expected one loaded Marketplace entry"})
        return report

    manager = entries[0].runtime_data
    repos = sorted(manager.repositories.list_installed,
                   key=lambda repo: repo.data.full_name.lower())
    report["installed"] = len(repos)
    for index, repo in enumerate(repos):
        name = repo.data.full_name
        if not repo.data.installed:
            report["skipped"].append(name)
            continue
        if index:
            await asyncio.sleep(3)
        try:
            # Equivalent to marketplace/repository/refresh in Core 2026.12.3.
            await repo.update_repository(ignore_issues=True, force=True)
            await manager.data.async_write()
        except (GitHubAnonymousRateLimitError, GitHubRateLimitError) as exc:
            report["failed"].append({"repository": name, "error": str(exc) or "GitHub rate limit"})
            report["skipped"].extend(r.data.full_name for r in repos[index+1:])
            break
        except Exception as exc:  # A single failed repo must not prevent the rest.
            report["failed"].append({"repository": name,
                                     "error": f"{type(exc).__name__}: {exc}"})
            _LOGGER.warning("Marketplace refresh failed for %s: %s", name, exc)
        else:
            report["refreshed"].append(name)
    return report


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Expose only a refresh service; no credentials or external scheduler."""
    lock = asyncio.Lock()

    async def refresh_service(call: ServiceCall):
        if lock.locked():
            return {"status": "already_running"}
        async with lock:
            try:
                report = await refresh_installed(hass)
            except Exception as exc:
                _LOGGER.exception("Could not enumerate Marketplace repositories")
                report = {"installed": None, "refreshed": [], "skipped": [],
                          "failed": [{"repository": "Marketplace",
                                      "error": f"{type(exc).__name__}: {exc}"}]}
            report["status"] = "failed" if report["failed"] else "ok"
            if report["failed"]:
                message = "\n".join(
                    f"- {item['repository']}: {item['error']}" for item in report["failed"]
                )
                if report["skipped"]:
                    message += "\n\nNot refreshed: " + ", ".join(report["skipped"])
                await hass.services.async_call(
                    "persistent_notification", "create",
                    {"title": "Marketplace refresh failed",
                     "notification_id": NOTICE,
                     "message": message}, blocking=True
                )
            else:
                await hass.services.async_call(
                    "persistent_notification", "dismiss",
                    {"notification_id": NOTICE}, blocking=True
                )
            _LOGGER.info("Marketplace refresh: %s of %s refreshed, %s failures, %s skipped",
                         len(report["refreshed"]), report["installed"],
                         len(report["failed"]), len(report["skipped"]))
            await async_send_summary(hass, entry.options, report)
            return report

    async_register_admin_service(
        hass, DOMAIN, SERVICE, refresh_service,
        supports_response=SupportsResponse.OPTIONAL
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Remove the refresh service when the integration is removed."""
    hass.services.async_remove(DOMAIN, SERVICE)
    return True
