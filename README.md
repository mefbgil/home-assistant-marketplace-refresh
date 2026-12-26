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
- Requires no extra credentials, external service or cron job.

This integration relies on internal Marketplace APIs. Those APIs can change without notice, and any future Home Assistant release may require changes to this integration. The normal Marketplace update checks continue to operate separately.

## Installation via Marketplace

1. In Home Assistant, open **Settings > Marketplace**.
2. Add a custom repository using the URL:
   `https://github.com/mefbgil/home-assistant-marketplace-refresh`.
3. Select **Integration** if prompted for the content type.
4. Install **Marketplace Repository Refresh**.
5. If prompted by Home Assistant, restart Core at a convenient time.
6. Open **Settings > Devices & services > Add integration**, search for **Marketplace Repository Refresh**, and confirm. There are no additional settings or tokens.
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

## Uninstall

Disable or delete the automation, remove this integration from Settings > Devices & services, then uninstall its repository from Marketplace. Restart Home Assistant if it requests one.

## Validation and compatibility

The initial local helper was syntax-checked and exercised with simulated repositories to validate success, failures, throttling, rate-limit handling and notification behavior. Actual Marketplace repository refresh commands were tested independently on Home Assistant Core 2026.12.3. The packaged custom integration and config flow have not yet been installed or exercised in a live instance.

Implementation references:
- [Core 2026.12.3 Marketplace repository refresh handler](https://github.com/home-assistant/core/blob/2026.12.3/homeassistant/components/marketplace/websocket/repository.py)
- [Marketplace repository format](https://contributors.home-assistant.io/marketplace/reference/repository-structure/)
