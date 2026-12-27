"""Shared lifecycle, scheduling, reporting and diagnostics for all refresh paths."""
import asyncio
import logging
from datetime import datetime

from homeassistant.const import EVENT_CORE_CONFIG_UPDATE
from homeassistant.core import callback
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DEFAULT_THROTTLE, DEFAULT_TIME, DOMAIN, NOTICE
from .notifications import async_send_summary
from .refresh import refresh_installed
from .schedule import next_run

_LOGGER = logging.getLogger(__name__)


class RefreshCoordinator:
    """One refresh at a time across scheduled, button and service requests."""

    def __init__(self, hass, entry):
        self.hass = hass
        self.entry = entry
        self.running = False
        self.last_refresh = None
        self.next_refresh = None
        self.stats = {}
        self.status = "never_run"
        self._task = None
        self._timer = None
        self._listeners = set()
        self._unsubs = []
        self._stopped = False
        self._schedule_key = None
        self._generation = 0
        self._store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")

    async def async_restore(self):
        """Restore the last completed run's diagnostic values, not its credentials."""
        try:
            data = await self._store.async_load()
            if data:
                timestamp = datetime.fromisoformat(data["last_refresh"])
                if timestamp.tzinfo is None:
                    raise ValueError("Naive stored completion timestamp")
                self.last_refresh = timestamp
                self.stats = data["stats"]
                self.status = data["status"]
        except Exception:
            _LOGGER.warning("Could not restore Marketplace refresh diagnostics", exc_info=True)

    @callback
    def async_add_listener(self, listener):
        self._listeners.add(listener)
        return lambda: self._listeners.discard(listener)

    @callback
    def _publish(self):
        for listener in tuple(self._listeners):
            listener()

    @callback
    def async_start(self):
        """Listen for live config changes and arm the next native HA timer."""
        self._unsubs.append(self.entry.add_update_listener(self._options_changed))
        self._unsubs.append(self.hass.bus.async_listen(
            EVENT_CORE_CONFIG_UPDATE, self._core_changed
        ))
        self._reschedule()

    async def _options_changed(self, hass, entry):
        self._reschedule()

    @callback
    def _core_changed(self, event):
        self._reschedule()

    @callback
    def _reschedule(self, force=False):
        if self._stopped:
            return
        options = self.entry.options
        key = (options.get("scheduled_enabled", True),
               options.get("refresh_time", DEFAULT_TIME), self.hass.config.time_zone)
        if not force and key == self._schedule_key:
            return
        self._schedule_key = key
        self._generation += 1
        generation = self._generation
        if self._timer is not None:
            self._timer()
            self._timer = None
        self.next_refresh = None
        if key[0]:
            self.next_refresh = next_run(dt_util.utcnow(), key[1], key[2])

            @callback
            def scheduled(now):
                if self._stopped or generation != self._generation:
                    return
                self._timer = None
                self._reschedule(force=True)
                self._start_refresh()

            self._timer = async_track_point_in_utc_time(
                self.hass, scheduled, self.next_refresh
            )
        self._publish()

    @callback
    def _start_refresh(self):
        if self._stopped or self.running:
            return None
        self.running = True
        self._task = self.entry.async_create_background_task(
            self.hass, self._run(), f"{DOMAIN} refresh", eager_start=False
        )
        self._publish()
        return self._task

    async def async_refresh(self):
        """Start immediately; overlapping requests get the legacy response."""
        task = self._start_refresh()
        if task is None:
            return {"status": "unavailable" if self._stopped else "already_running"}
        return await asyncio.shield(task)

    async def _run(self):
        try:
            options = dict(self.entry.options)
            try:
                report = await refresh_installed(
                    self.hass, options.get("throttle_seconds", DEFAULT_THROTTLE)
                )
            except Exception as exc:
                _LOGGER.exception("Could not enumerate Marketplace repositories")
                report = {"installed": None, "refreshed": [], "skipped": [],
                          "failed": [{"repository": "Marketplace",
                                      "error": f"{type(exc).__name__}: {exc}"}]}
            report["status"] = "failed" if report["failed"] else "ok"
            await self._notify_failure(report)
            await async_send_summary(self.hass, options, report)
            self.last_refresh = dt_util.utcnow()
            self.stats = {"installed": report["installed"],
                          **{key: len(report[key]) for key in ("refreshed", "failed", "skipped")}}
            self.status = report["status"]
            if "discord_notification" in report:
                self.stats["discord_notification"] = report["discord_notification"]
            try:
                await self._store.async_save({
                    "last_refresh": self.last_refresh.isoformat(),
                    "stats": self.stats, "status": self.status,
                })
            except Exception:
                _LOGGER.warning("Could not save Marketplace refresh diagnostics", exc_info=True)
            _LOGGER.info("Marketplace refresh: %s", self.stats)
            return report
        finally:
            self.running = False
            self._publish()

    async def _notify_failure(self, report):
        try:
            if report["failed"]:
                message = "\n".join(
                    f"- {item['repository']}: {item['error']}" for item in report["failed"]
                )
                if report["skipped"]:
                    message += "\n\nNot refreshed: " + ", ".join(report["skipped"])
                await self.hass.services.async_call(
                    "persistent_notification", "create",
                    {"title": "Marketplace refresh failed",
                     "notification_id": NOTICE, "message": message}, blocking=True
                )
            else:
                await self.hass.services.async_call(
                    "persistent_notification", "dismiss",
                    {"notification_id": NOTICE}, blocking=True
                )
        except Exception:
            _LOGGER.warning("Marketplace persistent notification failed", exc_info=True)
            report["persistent_notification"] = "failed"

    async def async_stop(self):
        """Remove live listeners and cancel the in-flight task before unloading."""
        self._stopped = True
        self._generation += 1
        if self._timer is not None:
            self._timer()
            self._timer = None
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        self.next_refresh = None
        if self._task and not self._task.done():
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
        self.running = False
        self._publish()
