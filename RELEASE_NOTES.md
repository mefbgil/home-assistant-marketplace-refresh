## v0.3.0 — Native scheduling and monitoring

**Upgrading? Disable your old daily Marketplace refresh automation before enabling the integrated schedule.** Native scheduling is off on existing installs until explicitly enabled, and on by default for new installs.

- Native daily refresh, default 5 AM in Home Assistant's local timezone.
- Configurable 1–60-second throttle (default 3 seconds).
- Discord reporting: disabled, failures only, or every completed refresh.
- Manual Refresh Now button and existing refresh action.
- Seven diagnostic sensors and a refresh-in-progress binary sensor.
- Last completed diagnostics persist across restart.
- Overlap prevention, timezone changes, live configuration and unload cleanup.
- No updates are installed; persistent notifications remain failure-only.

Existing Discord option values are retained. Use only one Discord reporting path to prevent duplicates. Restart Home Assistant after installing the update, configure the integration, then test with Refresh Now.

Designed for Home Assistant Core 2026.12.3. Offline simulated tests cover scheduling, throttling, notification behavior and lifecycle; live v0.3.0 UI and execution have not yet been validated.

AI-generated experimental software created with OpenAI ChatGPT. It may contain bugs, omissions or security vulnerabilities and is provided as-is without warranty or guaranteed support. Review the code and back up your configuration before installing.
