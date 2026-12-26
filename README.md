# Marketplace Repository Refresh

An experimental Home Assistant custom integration that exposes one local action for refreshing installed repository metadata in Home Assistant Marketplace (formerly HACS), with no update installation. Designed for Home Assistant Core 2026.12.3 and newer; later Core versions have not been tested.

## Important disclaimer

This integration was created with OpenAI ChatGPT. It is AI-generated, experimental software and may contain bugs, omissions, incorrect assumptions, compatibility issues or security vulnerabilities. It has not undergone independent security auditing or comprehensive live-system testing. It is not affiliated with or endorsed by Home Assistant, the Open Home Foundation, HACS or OpenAI.

Review the source before installing, back up your Home Assistant configuration, and test it on a non-critical installation if possible. Use at your own risk. The software is provided as-is, without warranties or guarantees, including fitness for a particular purpose, reliability or availability. No support or ongoing maintenance is guaranteed.

## What it does

- Finds all currently installed Marketplace repositories dynamically, including integrations, dashboard cards, themes and templates.
- Uses the same force-refresh and persistence operations used by the Marketplace UI on Core 2026.12.3.
- Runs sequentially, waiting three seconds between repository refreshes.
- Stops early when GitHub reports a rate limit. Other individual failures are recorded and processing continues.
- Reports failures in a Home Assistant persistent notification; a clean run clears the previous failure notice.
- Exposes an action restricted to administrators and trusted Home Assistant automations.
- Never calls the install, upgrade or uninstall operations.
- Optionally sends a compact Discord summary after each completed refresh (disabled by default).
- Requires no extra credentials, external service or cron job for refreshing; optional Discord delivery uses an existing Home Assistant notify action.

This integration relies on internal Marketplace APIs. Those APIs can change without notice, and any future Home Assistant release may require changes to this integration. The normal Marketplace update checks continue to operate separately.

## Installation via Marketplace

1. In Home Assistant, open **Settings > Marketplace**.
2. Add a custom repository using the URL:
   `https://github.com/mefbgil/home-assistant-marketplace-refresh`.
3. Select **Integration** if prompted for the content type.
4. Install **Marketplace Repository Refresh**.
5. If prompted by Home Assistant, restart Core at a convenient time.
6. Open **Settings > Devices & services > Add integration**, search for **Marketplace Repository Refresh**, and confirm. No tokens are required; Discord reporting can be configured afterward.
7. Verify that the following action appears in **Tools > Actions**: `milonet_marketplace_refresh.refresh`.

Custom repositories must be public and may require a connected GitHub account in Marketplace. See the [Home Assistant Marketplace documentation](https://www.home-assistant.io/integrations/marketplace/) for details.

## Schedule a daily refresh

Create an automation in the HA automation editor (Edit in YAML), using [automation.yaml](automation.yaml), or paste:

```yaml
alias: Marketplace - Refresh Installed Repositories
description: Refresh installed Marketplace repository metadata, without installing updates.
triggers:
  - trigger: time
    at: "05:00:00"
conditions: []
actions:
  - action: milonet_marketplace_refresh.refresh
    response_variable: refresh_result
mode: single
max_exceeded: silent
```

This runs at 5:00 AM in Home Assistant's configured timezone. You can also execute it manually from the automation editor. Inspect the trace for the refresh response, including installed, refreshed, failed and skipped repositories. The optional response is also available to other scripts invoking the action.

## Optional Discord reporting (v0.2.0)

After installing or updating and restarting Home Assistant, open **Settings > Devices & services > Marketplace Repository Refresh > Configure**.

- **Enable Discord summaries:** Off by default. Turn on to report both successful and failed completed refreshes.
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

**Avoid duplicate notifications when upgrading:** If you already have a Discord notify action in your refresh automation, remove it before enabling this integration option. The normal [automation.yaml](automation.yaml) is sufficient. Alternatively, leave the integration option disabled and use the standalone [automation_discord.yaml](automation_discord.yaml) example, editing its site name, notification action and channel ID.

## Uninstall

Disable or delete the automation, remove this integration from Settings > Devices & services, then uninstall its repository from Marketplace. Restart Home Assistant if it requests one.

## Validation and compatibility

The initial local helper was syntax-checked and exercised with simulated repositories to validate success, failures, throttling, rate-limit handling and notification behavior. Actual Marketplace repository refresh commands were tested independently on Home Assistant Core 2026.12.3. The v0.1.0 packaged integration has since been exercised on two Core 2026.12.3 installations. The v0.2.0 configurable Discord delivery has been checked using simulated notification calls; its new options UI and end-to-end delivery have not yet been tested in a live Home Assistant instance.

Implementation references:
- [Core 2026.12.3 Marketplace repository refresh handler](https://github.com/home-assistant/core/blob/2026.12.3/homeassistant/components/marketplace/websocket/repository.py)
- [Marketplace repository format](https://contributors.home-assistant.io/marketplace/reference/repository-structure/)
