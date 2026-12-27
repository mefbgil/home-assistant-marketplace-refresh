"""Refresh-only repository operations using the native Marketplace API."""
import asyncio
import logging

from homeassistant.components.marketplace.exceptions import (
    GitHubAnonymousRateLimitError,
    GitHubRateLimitError,
)

_LOGGER = logging.getLogger(__name__)


async def refresh_installed(hass, throttle=3):
    """Use the same refresh and persistence operations as Core's Marketplace UI."""
    report = {"installed": None, "refreshed": [], "failed": [], "skipped": []}
    entries = hass.config_entries.async_loaded_entries("marketplace")
    if len(entries) != 1:
        report["failed"].append({"repository": "Marketplace",
                                 "error": "Expected one loaded Marketplace entry"})
        return report

    manager = entries[0].runtime_data
    repos = sorted(manager.repositories.list_installed,
                   key=lambda repo: repo.data.full_name.lower())
    report["installed"] = len(repos)
    attempted = False
    for index, repo in enumerate(repos):
        name = repo.data.full_name
        if not repo.data.installed:
            report["skipped"].append(name)
            continue
        if attempted:
            await asyncio.sleep(throttle)
        attempted = True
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


