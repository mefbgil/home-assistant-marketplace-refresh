"""Offline unit tests with minimal HA interfaces; no running HA or network needed."""
import asyncio
import importlib
import sys
import types
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "custom_components.milonet_marketplace_refresh"
sys.path.insert(0, str(ROOT))


def module(name, **attrs):
    obj = types.ModuleType(name)
    obj.__dict__.update(attrs)
    sys.modules[name] = obj
    return obj


# Minimal public HA interfaces used by the integration.
class RateLimit(Exception):
    pass


class AnonymousRateLimit(Exception):
    pass


class FakeStore:
    def __init__(self, *args):
        self.data = None

    async def async_load(self):
        return self.data

    async def async_save(self, data):
        self.data = data


class FakeEntity:
    async def async_added_to_hass(self):
        pass

    def async_on_remove(self, fn):
        self.unsub = fn

    def async_write_ha_state(self):
        pass


class FakeFlow:
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__()

    def async_create_entry(self, **kwargs):
        return kwargs

    def async_show_form(self, **kwargs):
        return kwargs


class FakeSelector:
    def __init__(self, config=None):
        self.config = config


module("probatio", Schema=lambda value: value, Required=lambda key, default=None: key,
       Optional=lambda key, default=None: key)
module("homeassistant.helpers.selector", NumberSelector=FakeSelector, SelectSelector=FakeSelector,
       TimeSelector=FakeSelector, NumberSelectorConfig=dict, SelectSelectorConfig=dict,
       NumberSelectorMode=types.SimpleNamespace(BOX="box"),
       SelectSelectorMode=types.SimpleNamespace(DROPDOWN="dropdown"))


module("homeassistant")
module("homeassistant.components")
module("homeassistant.components.marketplace")
module("homeassistant.components.marketplace.exceptions",
       GitHubRateLimitError=RateLimit, GitHubAnonymousRateLimitError=AnonymousRateLimit)
module("homeassistant.config_entries", ConfigEntry=object, ConfigFlow=FakeFlow, OptionsFlow=FakeFlow)
module("homeassistant.const", Platform=types.SimpleNamespace(BUTTON="button", SENSOR="sensor",
       BINARY_SENSOR="binary_sensor"), EVENT_CORE_CONFIG_UPDATE="core_config_updated",
       EntityCategory=types.SimpleNamespace(DIAGNOSTIC="diagnostic"))
module("homeassistant.core", HomeAssistant=object, ServiceCall=object,
       SupportsResponse=types.SimpleNamespace(OPTIONAL="optional"), callback=lambda fn: fn)
module("homeassistant.helpers", config_validation=types.SimpleNamespace(config_entry_only_config_schema=lambda x: x))
module("homeassistant.helpers.service", async_register_admin_service=Mock())
module("homeassistant.helpers.event", async_track_point_in_utc_time=Mock(return_value=Mock()))
module("homeassistant.helpers.storage", Store=FakeStore)
module("homeassistant.helpers.entity", Entity=FakeEntity)
module("homeassistant.util", dt=types.SimpleNamespace(utcnow=lambda: datetime.now(timezone.utc)))
module("homeassistant.components.button", ButtonEntity=FakeEntity)
module("homeassistant.components.sensor", SensorEntity=FakeEntity,
       SensorDeviceClass=types.SimpleNamespace(TIMESTAMP="timestamp"))
module("homeassistant.components.binary_sensor", BinarySensorEntity=FakeEntity)

integration = importlib.import_module(PACKAGE)
schedule = importlib.import_module(PACKAGE + ".schedule")
refresh = importlib.import_module(PACKAGE + ".refresh")
coordinator = importlib.import_module(PACKAGE + ".coordinator")
notifications = importlib.import_module(PACKAGE + ".notifications")
button = importlib.import_module(PACKAGE + ".button")
sensor = importlib.import_module(PACKAGE + ".sensor")
binary = importlib.import_module(PACKAGE + ".binary_sensor")
config_flow = importlib.import_module(PACKAGE + ".config_flow")


def utc(value):
    return datetime.fromisoformat(value).replace(tzinfo=timezone.utc)


def repo(name, error=None, installed=True):
    return types.SimpleNamespace(data=types.SimpleNamespace(full_name=name, installed=installed),
                                 update_repository=AsyncMock(side_effect=error))


def hass_with(repos):
    manager = types.SimpleNamespace(repositories=types.SimpleNamespace(list_installed=repos),
                                   data=types.SimpleNamespace(async_write=AsyncMock()))
    entries = types.SimpleNamespace(async_loaded_entries=Mock(return_value=[
        types.SimpleNamespace(runtime_data=manager)]), async_update_entry=Mock(),
        async_forward_entry_setups=AsyncMock(), async_unload_platforms=AsyncMock(return_value=True))
    return types.SimpleNamespace(config_entries=entries,
                                 config=types.SimpleNamespace(time_zone="America/New_York", location_name="Home"),
                                 services=types.SimpleNamespace(async_call=AsyncMock(), async_remove=Mock()),
                                 bus=types.SimpleNamespace(async_listen=Mock(return_value=Mock()))), manager


def entry(options=None):
    return types.SimpleNamespace(entry_id="test", version=1, options=options or {},
                                 add_update_listener=Mock(return_value=Mock()),
                                 async_create_background_task=lambda hass, coro, name, eager_start: asyncio.create_task(coro))


class ConfigTests(unittest.IsolatedAsyncioTestCase):
    async def test_options_defaults_validation_and_save(self):
        flow = config_flow.MarketplaceRefreshOptionsFlow()
        flow.hass, _ = hass_with([])
        flow.hass.services.has_service = Mock(return_value=True)
        flow.config_entry = entry()
        form = await flow.async_step_init()
        self.assertIn("refresh_time", form["data_schema"])
        self.assertIn("discord_mode", form["data_schema"])
        invalid = await flow.async_step_init({"throttle_seconds": 0, "discord_mode": "all",
                                             "discord_channel_id": "bad", "refresh_time": "bad"})
        self.assertEqual(set(invalid["errors"]), {"throttle_seconds", "discord_channel_id", "refresh_time"})
        result = await flow.async_step_init({"scheduled_enabled": True, "refresh_time": "06:30",
                                            "throttle_seconds": 3.0, "discord_mode": "failures",
                                            "discord_channel_id": "123456"})
        self.assertEqual(result["data"]["refresh_time"], "06:30:00")
        self.assertEqual(result["data"]["throttle_seconds"], 3)
        self.assertTrue(result["data"]["discord_enabled"])


class SchedulingTests(unittest.TestCase):
    def test_daily_and_timezone(self):
        self.assertEqual(schedule.next_run(utc("2026-12-27T08:00:00"), "05:00:00", "America/New_York"), utc("2026-12-27T10:00:00"))
        self.assertEqual(schedule.next_run(utc("2026-12-27T10:00:00"), "05:00:00", "America/New_York"), utc("2026-12-28T10:00:00"))
        self.assertEqual(schedule.next_run(utc("2026-12-27T08:00:00"), "05:00:00", "Asia/Manila"), utc("2026-12-27T21:00:00"))

    def test_dst_gap_and_fold(self):
        self.assertEqual(schedule.next_run(utc("2026-03-08T00:00:00"), "02:30:00", "America/New_York"), utc("2026-03-09T06:30:00"))
        self.assertEqual(schedule.next_run(utc("2026-11-01T00:00:00"), "01:30:00", "America/New_York"), utc("2026-11-01T05:30:00"))
        self.assertEqual(schedule.next_run(utc("2026-11-01T05:45:00"), "01:30:00", "America/New_York"), utc("2026-11-02T06:30:00"))


class RefreshTests(unittest.IsolatedAsyncioTestCase):
    async def test_success_failure_skip_throttle(self):
        a, b, c, d = repo("a", installed=False), repo("b"), repo("c", ValueError("bad")), repo("d")
        hass, manager = hass_with([d, c, b, a])
        with patch.object(refresh.asyncio, "sleep", new_callable=AsyncMock) as sleep:
            result = await refresh.refresh_installed(hass, 4)
        self.assertEqual(result["installed"], 4)
        self.assertEqual(result["refreshed"], ["b", "d"])
        self.assertEqual(result["skipped"], ["a"])
        self.assertEqual(result["failed"][0]["repository"], "c")
        self.assertEqual([call.args for call in sleep.await_args_list], [(4,), (4,)])
        a.update_repository.assert_not_called()
        b.update_repository.assert_awaited_once_with(ignore_issues=True, force=True)
        self.assertEqual(manager.data.async_write.await_count, 2)

    async def test_rate_limit_stops(self):
        for error in (RateLimit("limited"), AnonymousRateLimit("limited")):
            a, b = repo("a", error), repo("b")
            hass, manager = hass_with([a,b])
            result = await refresh.refresh_installed(hass)
            self.assertEqual(result["skipped"], ["b"])
            b.update_repository.assert_not_called()
            manager.data.async_write.assert_not_called()

    async def test_missing_marketplace(self):
        hass, _ = hass_with([])
        hass.config_entries.async_loaded_entries.return_value = []
        result = await refresh.refresh_installed(hass)
        self.assertIsNone(result["installed"])
        self.assertEqual(len(result["failed"]), 1)


class CoordinatorTests(unittest.IsolatedAsyncioTestCase):
    async def test_modes_and_diagnostics(self):
        hass, manager = hass_with([repo("a")])
        e = entry({"discord_mode":"all","discord_channel_id":"123456789"})
        c = coordinator.RefreshCoordinator(hass,e)
        result = await c.async_refresh()
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["discord_notification"], "sent")
        self.assertEqual(c.stats["refreshed"],1)
        self.assertIsNotNone(c.last_refresh)
        self.assertEqual(c.status,"ok")
        self.assertFalse(c.running)
        self.assertEqual(hass.services.async_call.await_args_list[0].args[:2],("persistent_notification","dismiss"))
        self.assertIn("1/1 refreshed",hass.services.async_call.await_args_list[1].args[2]["message"])
        restored = coordinator.RefreshCoordinator(hass,e)
        restored._store = c._store
        await restored.async_restore()
        self.assertEqual(restored.stats,c.stats)
        self.assertEqual(restored.last_refresh,c.last_refresh)

    async def test_failure_notification_and_delivery_isolation(self):
        hass, _ = hass_with([repo("a", ValueError("bad"))])
        c = coordinator.RefreshCoordinator(hass,entry({"discord_mode":"failures","discord_channel_id":"123"}))
        hass.services.async_call.side_effect = [None, RuntimeError("discord")]
        result = await c.async_refresh()
        self.assertEqual(result["status"],"failed")
        self.assertEqual(result["discord_notification"],"failed")
        self.assertEqual(hass.services.async_call.await_args_list[0].args[:2],("persistent_notification","create"))

    async def test_concurrency_and_unload(self):
        gate = asyncio.Event()
        a = repo("a")
        a.update_repository.side_effect = lambda **kw: None
        async def wait(**kw):
            await gate.wait()
        a.update_repository.side_effect = wait
        hass, _ = hass_with([a])
        c = coordinator.RefreshCoordinator(hass,entry())
        first = asyncio.create_task(c.async_refresh())
        await asyncio.sleep(0)
        self.assertTrue(c.running)
        self.assertEqual(await c.async_refresh(), {"status":"already_running"})
        await c.async_stop()
        with self.assertRaises(asyncio.CancelledError):
            await first
        self.assertFalse(c.running)
        self.assertEqual(await c.async_refresh(), {"status":"unavailable"})

    async def test_timer_reconfigure_and_stale_callback(self):
        hass, _ = hass_with([repo("a")])
        e = entry()
        c = coordinator.RefreshCoordinator(hass,e)
        tracker = Mock(side_effect=lambda *args: Mock())
        with patch.object(coordinator,"async_track_point_in_utc_time",tracker):
            c.async_start()
            old_cancel = c._timer
            old_callback = tracker.call_args.args[1]
            self.assertIsNotNone(c.next_refresh)
            e.options = {"refresh_time":"06:00:00"}
            await c._options_changed(hass,e)
            old_cancel.assert_called_once()
            old_callback(datetime.now(timezone.utc))
            self.assertFalse(c.running)
            hass.config.time_zone = "Asia/Manila"
            c._core_changed(None)
            self.assertEqual(tracker.call_count,3)
            callback = tracker.call_args.args[1]
            callback(datetime.now(timezone.utc))
            self.assertTrue(c.running)
            await c._task
            self.assertEqual(tracker.call_count,4)
            e.options = {"scheduled_enabled":False}
            await c._options_changed(hass,e)
            self.assertIsNone(c.next_refresh)
            await c.async_stop()
            self.assertFalse(c._unsubs)

    async def test_migration_service_and_entities(self):
        hass,_ = hass_with([repo("a")])
        e=entry({"discord_enabled":True})
        self.assertTrue(await integration.async_migrate_entry(hass,e))
        self.assertEqual(hass.config_entries.async_update_entry.call_args.kwargs["options"],{"discord_enabled":True,"scheduled_enabled":False})
        self.assertEqual(notifications.discord_mode(e.options),"all")
        e.options={"scheduled_enabled":False}
        self.assertTrue(await integration.async_setup_entry(hass,e))
        self.assertIsNotNone(e.runtime_data)
        entities=[]
        for platform in (sensor,binary,button):
            await platform.async_setup_entry(hass,e,entities.extend)
        self.assertEqual(len(entities),9)
        self.assertEqual(len({x._attr_unique_id for x in entities}),9)
        await entities[-1].async_press()
        self.assertEqual(e.runtime_data.status,"ok")
        self.assertTrue(await integration.async_unload_entry(hass,e))
        hass.services.async_remove.assert_called_once()

    async def test_off_and_failures_only_success(self):
        for opts in ({}, {"discord_mode":"failures","discord_channel_id":"123"}):
            hass,_ = hass_with([repo("a")])
            c=coordinator.RefreshCoordinator(hass,entry(opts))
            result=await c.async_refresh()
            self.assertNotIn("discord_notification",result)
            self.assertEqual(hass.services.async_call.await_count,1)


if __name__ == "__main__":
    unittest.main()
