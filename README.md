# Marketplace Repository Refresh

An experimental Home Assistant custom integration that provides native scheduling, a manual refresh button and a local action for refreshing installed repository metadata in Home Assistant Marketplace (formerly HACS), with no update installation. Designed for Home Assistant Core 2026.12.3 and newer; later Core versions have not been tested.

## Important disclaimer

This integration was created with OpenAI ChatGPT. It is AI-generated, experimental software and may contain bugs, omissions, incorrect assumptions, compatibility issues or security vulnerabilities. It has not undergone independent security auditing or comprehensive live-system testing. It is not affiliated with or endorsed by Home Assistant, the Open Home Foundation, HACS or OpenAI.

Review the source before installing, back up your Home Assistant configuration, and test it on a non-critical installation if possible. Use at your own risk. The software is provided as-is, without warranties or guarantees, including fitness for a particular purpose, reliability or availability. No support or ongoing maintenance is guaranteed.

## What it does

- Finds all currently installed Marketplace repositories dynamically, including integrations, dashboard cards, themes and templates.
- Uses the same force-refresh and persistence operations used by the Marketplace UI on Core 2026.12.3.
- Runs sequentially, with a configurable 1–60-second delay (default three seconds).
- Schedules a daily refresh inside Home Assistant at a configurable local time (default 5 AM). No automation, cron job or external scheduler required.
- Provides a manual refresh button and diagnostic entities, with the last completed run restored after restart.
- Stops early when GitHub reports a rate limit. Other individual failures are recorded and processing continues.
- Reports failures in a Home Assistant persistent notification; a clean run clears the previous failure notice.
- Exposes an action restricted to administrators and trusted Home Assistant automations.
- Never calls the install, upgrade or uninstall operations.
- Optionally sends a compact Discord summary after every completed refresh or only on failures (disabled by default).
- Requires no extra credentials, external service or cron job for refreshing; optional Discord delivery uses an existing Home Assistant notify action.

This integration relies on internal Marketplace APIs. Those APIs can change without notice, and any future Home Assistant release may require changes to this integration. The normal Marketplace update checks continue to operate separately.

## Installation via Marketplace

1. In Home Assistant, open **Settings > Marketplace**.
2. Add a custom repository using the URL:
   `https://github.com/mefbgil/home-assistant-marketplace-refresh`.
3. Select **Integration** if prompted for the content type.
4. Install **Marketplace Repository Refresh**.
5. If prompted by Home Assistant, restart Core at a convenient time.
6. Open **Settings > Devices & services > Add integration**, search for **Marketplace Repository Refresh**, and confirm. No tokens are required; scheduling and Discord reporting can be configured afterward.
7. Verify that the following action appears in **Tools > Actions**: `milonet_marketplace_refresh.refresh`.

Custom repositories must be public and may require a connected GitHub account in Marketplace. See the [Home Assistant Marketplace documentation](https://www.home-assistant.io/integrations/marketplace/) for details.

## Native daily scheduling (v0.3.0)

Open **Settings > Devices & services > Marketplace Repository Refresh > Configure**.

| Option | Default |
|---|---|
| Enable daily scheduled refresh | On for new installations; off for upgrades from v0.1/v0.2 |
| Daily refresh time | 05:00:00 in Home Assistant's configured timezone |
| Seconds between repository refreshes | 3 (range 1–60) |

**Upgrading from v0.1 or v0.2:** The existing action and Discord options are preserved. Scheduling is intentionally off until you enable it. Disable your previous Marketplace refresh automation first, then enable native scheduling. If you used the automation's Discord action, configure integrated Discord delivery before deleting the old automation. No existing automation is altered or deleted automatically.

The integration uses a native Home Assistant point-in-time timer and reschedules when the local time, timezone or schedule option changes. A nonexistent daylight-saving wall time is skipped; an ambiguous fall-back time fires at its first occurrence only. Missed runs while Home Assistant is offline are not replayed. An overlapping invocation is skipped rather than queued. Configuration changes apply to the next refresh; an active refresh uses its original throttle and notification settings.

## Manual refresh and diagnostics

Press **Marketplace Repository Refresh Refresh Now**, or call `milonet_marketplace_refresh.refresh` (existing administrator-restricted service, optional response). The button follows normal Home Assistant entity control permissions.

| Entity | Value |
|---|---|
| Last Refresh | Completion timestamp of the last completed run |
| Next Refresh | Next scheduled occurrence; unknown if disabled |
| Installed Repositories | Installed count at last run |
| Refreshed Repositories | Successfully refreshed count |
| Failed Repositories | Failure count |
| Skipped Repositories | Skipped count |
| Refresh Status | never_run, running, ok or failed; Discord delivery status attribute when applicable |
| Refresh In Progress | Binary sensor, on while a run is active |

The last completed timestamp, counters and status are saved locally across restarts. Unknown values before the first completed run are intentional. The previous YAML examples remain available for users who prefer external scheduling; disable native scheduling to use them. All trigger paths share the same overlap guard.

## Optional Discord reporting

After installing or updating and restarting Home Assistant, open **Settings > Devices & services > Marketplace Repository Refresh > Configure**.

- **Discord reporting mode:** Disabled (default), Failures only, or Every completed refresh. Existing v0.2 enabled settings map to Every completed refresh.
- **Site name:** A friendly label, defaulting to the Home Assistant location name.
- **Discord notification action:** An existing, registered Discord notify action, e.g. `notify.discord_chat`.
- **Discord channel ID:** The numeric ID of the destination channel (not a token or webhook URL).

Set up Home Assistant's [Discord integration](https://www.home-assistant.io/integrations/discord/) and ensure the bot can send messages to that channel before enabling this option. Settings are stored locally; no Discord credentials are requested by this integration.

Example:

```
✅ **Home · Marketplace** — 37/37 refreshed | 0 failed | 0 skipped
⚠️ **Home · Marketplace** — 35/37 refreshed | 1 failed | 1 skipped
Failed: example/repository
```

A failed Discord delivery is logged and reported as `discord_notification: failed` in the action response; it does not change the repository refresh result. An overlapping invocation returns `already_running` without sending a duplicate summary. Home Assistant persistent notifications remain failure-only.

**Avoid duplicate notifications when upgrading:** If you already have a Discord notify action in your refresh automation, remove it before enabling this integration option. No automation is required in v0.3.0. If you prefer external automation, disable native scheduling and use [automation.yaml](automation.yaml), or disable integrated Discord reporting too and use [automation_discord.yaml](automation_discord.yaml).

## Uninstall

Disable or delete any legacy automation, remove this integration from Settings > Devices & services, then uninstall its repository from Marketplace. Restart Home Assistant if it requests one.

## Validation and compatibility

The initial local helper was syntax-checked and exercised with simulated repositories to validate success, failures, throttling, rate-limit handling and notification behavior. Actual Marketplace repository refresh commands were tested independently on Home Assistant Core 2026.12.3. The v0.1.0 packaged integration has since been exercised on two Core 2026.12.3 installations. The v0.3.0 scheduler, refresh coordinator, diagnostics, compatibility migration, and notification delivery are covered by simulated tests. The new UI, native timer and full end-to-end execution have not yet been tested against a running Home Assistant instance. Run the offline tests with `python3 -m unittest discover -s tests -v` from the repository root.

Implementation references:
- [Core 2026.12.3 Marketplace repository refresh handler](https://github.com/home-assistant/core/blob/2026.12.3/homeassistant/components/marketplace/websocket/repository.py)
- [Marketplace repository format](https://contributors.home-assistant.io/marketplace/reference/repository-structure/)
