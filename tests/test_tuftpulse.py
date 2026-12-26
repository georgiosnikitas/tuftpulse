import copy
import os
import runpy
import sys
import tempfile
import time
import unittest
from unittest.mock import patch


sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tuftpulse"))

from tuftpulse_device import DeviceController
from tuftpulse_model import (
    ALARM_MS, App, PreferenceStore, alarm_time, defaults, duration_text,
    time_text, valid_preferences,
)
from tuftpulse_ui import Renderer


class Clock:
    PERIOD = 1 << 30

    def __init__(self):
        self.ticks = 0
        self.wall_ms = 1767270870000  # 2026-01-01 12:34:30 UTC

    def ticks_ms(self):
        return self.ticks

    def ticks_add(self, ticks, delta):
        return (ticks + delta) % self.PERIOD

    def ticks_diff(self, a, b):
        return (a - b + self.PERIOD // 2) % self.PERIOD - self.PERIOD // 2

    def time(self):
        return self.wall_ms // 1000

    def localtime(self, epoch):
        return time.gmtime(epoch)

    def advance(self, milliseconds):
        self.ticks = self.ticks_add(self.ticks, milliseconds)
        self.wall_ms += milliseconds


class Store:
    def __init__(self, value=None):
        self.value = copy.deepcopy(value)
        self.saves = 0
        self.error = None

    def load(self):
        if self.error:
            raise self.error
        return copy.deepcopy(self.value)

    def save(self, data):
        if self.error:
            raise self.error
        self.saves += 1
        self.value = copy.deepcopy(data)


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.store = Store()
        self.app = App(self.clock, self.store)

    def press(self, key):
        self.app.press(key, self.clock.ticks_ms())

    def advance(self, ms):
        self.clock.advance(ms)
        self.app.tick(self.clock.ticks_ms())

    def test_defaults_and_formatting(self):
        self.assertEqual(self.app.page, "presets")
        self.assertEqual(self.app.preset, 1)
        self.assertEqual(self.app.prefs, defaults())
        self.assertEqual(duration_text(0), "0s")
        self.assertEqual(duration_text(3661), "1h 1m 1s")
        self.assertEqual(time_text(3599), "59:59")
        self.assertEqual(time_text(3601), "01:00:01")
        self.assertEqual(alarm_time(65), "01:05")

    def test_validation_rejects_bad_types_and_alarm_shapes(self):
        cases = [
            {"seconds": 1}, {"preset_seconds": [900, 0, 7200, 0]},
            {"preset_seconds": [900, 2700, 7200, 360000]},
            {"preset_seconds": [True, 2700, 7200, 0]}, {"alert": "rgb"},
            {"theme": "other"}, {"time_zone": "UTC+15"},
            {"clock_alarm": {"minute": 60}},
            {"clock_alarm": {"minute": 1440, "last_day": None}},
            {"clock_alarm": {"minute": 0, "last_day": 42}},
        ]
        self.assertFalse(valid_preferences([]))
        for change in cases:
            with self.subTest(change=change):
                prefs = defaults()
                prefs.update(change)
                self.assertFalse(valid_preferences(prefs))
        prefs = defaults()
        prefs["clock_alarm"] = {"minute": 0, "last_day": None}
        self.assertTrue(valid_preferences(prefs))

    def test_bad_preferences_and_storage_errors_are_visible(self):
        bad = App(self.clock, Store({"seconds": "yes"}))
        self.assertEqual(bad.prefs, defaults())
        self.assertEqual(bad.warning, "Could Not Load Settings")
        self.store.error = OSError(5, "disk error")
        failed = App(self.clock, self.store)
        self.assertEqual(failed.warning, "Could Not Load Settings")
        failed.save()
        self.assertEqual(failed.warning, "Could Not Save Settings")
        self.store.error = None
        failed.save()
        self.assertEqual(failed.warning, "")

    def test_preset_navigation_start_clock_and_toggle_seconds(self):
        self.press("up")
        self.assertEqual(self.app.preset, 0)
        self.press("up")
        self.assertEqual(self.app.preset, 3)
        self.press("down")
        self.press("b")
        self.assertEqual(self.app.session["label"], "Sprint")
        self.press("a")
        self.assertEqual(self.app.page, "clock")
        self.press("b")
        self.assertFalse(self.app.prefs["seconds"])
        self.assertFalse(self.store.value["seconds"])
        self.press("a")
        self.assertEqual(self.app.page, "timer")

    def test_pause_resume_and_completion_at_deadline(self):
        self.app.start("Sprint", 90, 0)
        self.advance(30000)
        self.assertEqual(self.app.remaining_seconds(self.clock.ticks), 60)
        self.advance(59001)
        self.assertEqual(self.app.remaining_seconds(self.clock.ticks), 1)
        self.press("b")
        self.advance(50000)
        self.assertEqual(self.app.remaining_seconds(self.clock.ticks), 1)
        self.press("b")
        self.advance(998)
        self.assertEqual(self.app.page, "timer")
        self.advance(1)
        self.assertEqual(self.app.page, "done")
        self.assertTrue(self.app.celebrating(self.clock.ticks))
        self.assertEqual(self.app.effect_elapsed(self.clock.ticks), 0)
        self.assertEqual(self.app.led_mode(self.clock.ticks), "pulse")
        self.advance(ALARM_MS - 1)
        self.assertTrue(self.app.celebrating(self.clock.ticks))
        self.assertEqual(self.app.effect_elapsed(self.clock.ticks), ALARM_MS - 1)
        self.advance(1)
        self.assertEqual(self.app.page, "done")
        self.assertFalse(self.app.celebrating(self.clock.ticks))
        self.assertEqual(self.app.effect_elapsed(self.clock.ticks), 0)
        self.assertEqual(self.app.led_mode(self.clock.ticks), "off")

    def test_completion_caught_late_and_while_settings_open(self):
        self.app.start("Focus", 1, 0)
        self.press("c")
        self.press("b")
        self.assertEqual(self.app.page, "edit")
        self.advance(12000)
        self.assertEqual(self.app.page, "edit")
        self.assertFalse(self.app.celebrating(self.clock.ticks))
        self.press("a")
        self.press("a")
        self.assertEqual(self.app.page, "done")
        self.assertIsNone(self.app.led_until)

    def test_completion_from_clock_and_restart_or_exit(self):
        self.app.start("Focus", 1, 0)
        self.press("a")
        self.advance(1000)
        self.assertEqual(self.app.page, "done")
        self.press("b")
        self.assertEqual(self.app.page, "timer")
        self.assertEqual(self.app.session["duration"], 1)
        self.advance(1000)
        self.press("a")
        self.assertEqual(self.app.page, "clock")
        self.assertIsNone(self.app.session)
        self.press("a")
        self.assertEqual(self.app.page, "presets")

    def test_timer_wrap_and_reset(self):
        self.clock.ticks = self.clock.PERIOD - 500
        self.app.start("Custom", 1, self.clock.ticks)
        self.advance(999)
        self.assertEqual(self.app.remaining_seconds(self.clock.ticks), 1)
        self.advance(1)
        self.assertEqual(self.app.page, "done")
        self.assertTrue(self.app.celebrating(self.clock.ticks))
        self.press("c")
        self.assertIsNone(self.app.session)
        self.app.start("Custom", 1, self.clock.ticks)
        self.press("reset")
        self.assertEqual(self.app.page, "presets")

    def test_duration_editor_validation_and_custom_default(self):
        self.app.preset = 3
        self.press("b")
        self.assertEqual(self.app.page, "custom")
        self.press("b")
        self.assertTrue(self.app.time_error)
        self.press("up")
        self.assertEqual(self.app.values, [0, 1, 0])
        self.assertFalse(self.app.time_error)
        self.press("c")
        self.press("down")
        self.assertEqual(self.app.values[2], 59)
        self.press("b")
        self.assertEqual(self.app.session["duration"], 119)
        self.press("reset")
        self.press("c")
        self.press("b")
        self.app.edit_row = 3
        self.press("b")
        self.press("b")
        self.assertEqual(self.app.page, "edit")
        self.assertEqual(self.store.value["preset_seconds"][3], 0)
        self.app.edit_row = 0
        self.press("b")
        self.app.values = [0, 0, 0]
        self.press("b")
        self.assertTrue(self.app.time_error)
        self.press("a")
        self.assertEqual(self.app.page, "edit")

    def test_settings_cycles_and_return(self):
        self.press("c")
        self.app.settings_row = 1
        self.press("b")
        self.assertEqual(self.app.prefs["time_zone"], "UTC")
        self.press("b")
        self.assertEqual(self.app.prefs["time_zone"], "UTC+1")
        self.assertEqual(self.app.clock_parts()[3:5], (13, 34))
        self.app.settings_row = 2
        self.press("b")
        self.assertFalse(self.app.prefs["seconds"])
        self.app.settings_row = 4
        self.press("b")
        self.assertEqual(self.app.led_mode(self.clock.ticks), "steady")
        self.press("b")
        self.assertEqual(self.app.led_mode(self.clock.ticks), "off")
        self.app.settings_row = 5
        self.press("b")
        self.assertEqual(self.app.prefs["theme"], "latte")
        self.app.settings_row = 6
        self.press("b")
        self.assertEqual(self.app.page, "coffee")
        self.press("a")
        self.press("a")
        self.assertEqual(self.app.page, "presets")

    def test_clock_alarm_set_trigger_once_daily_and_disable(self):
        self.press("c")
        self.app.settings_row = 3
        self.press("b")
        self.assertEqual(self.app.values, [12, 34])
        self.press("b")
        self.assertEqual(self.store.value["clock_alarm"]["last_day"], "2026-01-01")
        self.advance(1000)
        self.assertEqual(self.app.led_mode(self.clock.ticks), "off")
        self.advance(24 * 3600000 - 1000)
        self.assertEqual(self.app.led_mode(self.clock.ticks), "pulse")
        self.assertEqual(self.app.effect_elapsed(self.clock.ticks), 0)
        saves = self.store.saves
        self.advance(1000)
        self.assertEqual(self.store.saves, saves)
        self.advance(9000)
        self.assertIsNone(self.app.clock_until)
        self.app.settings_row = 3
        self.press("b")
        self.press("c")
        self.press("c")
        self.press("up")
        self.assertFalse(self.app.alarm_enabled)
        self.press("b")
        self.assertIsNone(self.app.prefs["clock_alarm"])

    def test_alarm_led_off_and_completion_visual_are_independent(self):
        self.app.prefs["alert"] = "off"
        self.app.prefs["clock_alarm"] = {"minute": 12 * 60 + 34, "last_day": None}
        self.app.tick(self.clock.ticks)
        self.app.start("Sprint", 1, 0)
        self.advance(1000)
        self.assertEqual(self.app.led_mode(self.clock.ticks), "pulse")
        self.assertTrue(self.app.celebrating(self.clock.ticks))
        self.advance(9000)
        self.assertEqual(self.app.led_mode(self.clock.ticks), "off")
        self.assertTrue(self.app.celebrating(self.clock.ticks))
        self.advance(1000)
        self.assertFalse(self.app.celebrating(self.clock.ticks))

    def test_cancel_editors_and_wrap_selection(self):
        self.app.preset = 3
        self.press("b")
        self.press("a")
        self.press("c")
        self.press("up")
        self.assertEqual(self.app.settings_row, 6)
        self.app.settings_row = 0
        self.press("b")
        self.press("up")
        self.assertEqual(self.app.edit_row, 3)
        self.press("a")
        self.app.settings_row = 3
        self.press("b")
        self.app.field = 0
        self.app.values[0] = 23
        self.press("up")
        self.assertEqual(self.app.values[0], 0)
        self.press("a")
        self.assertIsNone(self.app.prefs["clock_alarm"])


class PersistenceTests(unittest.TestCase):
    def test_real_file_roundtrip_and_missing_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            store = PreferenceStore(os.path.join(directory, "state", "app.json"))
            self.assertIsNone(store.load())
            store.save(defaults())
            self.assertEqual(store.load(), defaults())
            with open(store.path, "w") as target:
                target.write("{bad")
            with self.assertRaises(ValueError):
                store.load()

    def test_io_errors_propagate(self):
        store = PreferenceStore("/state/tuftpulse.json")
        with patch("builtins.open", side_effect=OSError(13, "denied")):
            with self.assertRaises(OSError):
                store.load()
        with patch("tuftpulse_model.os.stat", side_effect=OSError(13, "denied")):
            with self.assertRaises(OSError):
                store.save(defaults())


class FakeShape:
    def __getattr__(self, name):
        def make(*args):
            return (name, args)
        return make


class FakeColor:
    def rgb(self, *args):
        return args


class FakeBrush:
    CONICAL = 1

    def gradient(self, *args):
        return FakeGradient()


class FakeGradient:
    def geometry(self, *args):
        self.args = args


class FakeFont:
    def load(self, path):
        return path


class FakeScreen:
    X2 = 2

    def __init__(self):
        self.operations = []
        self.pen = None
        self.font = None

    def shape(self, shape):
        self.operations.append(("shape", shape, self.pen))

    def rectangle(self, x, y, w, h):
        self.operations.append(("rectangle", x, y, w, h, self.pen))

    def put(self, x, y):
        pass

    def measure_text(self, text, size):
        return len(text) * size * 0.53, size

    def text(self, message, x, y, size):
        self.operations.append(("text", message, x, y, size))

    def clear(self):
        self.operations = []


class FakeBadge:
    def __init__(self):
        self.down = set()
        self.up = set()
        self.holding = set()
        self.level = None
        self.reads = 0

    def pressed(self, button):
        return button in self.down

    def released(self, button):
        return button in self.up

    def held(self, button):
        return button in self.holding

    def caselights(self, level):
        self.level = level

    def battery_level(self):
        self.reads += 1
        return 73

    def mode(self, mode):
        self.display_mode = mode


class DeviceTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.app = App(self.clock, Store())
        self.screen = FakeScreen()
        self.renderer = Renderer(self.screen, FakeColor(), FakeShape(), FakeBrush(), FakeFont())
        self.badge = FakeBadge()
        self.controller = DeviceController(
            self.badge, {name: name for name in ("a", "b", "c", "up", "down")},
            self.app, self.renderer, self.clock)

    def frame(self, pressed=(), released=(), held=(), advance=0):
        self.clock.advance(advance)
        self.badge.down = set(pressed)
        self.badge.up = set(released)
        self.badge.holding = set(held)
        self.controller.update()

    def test_b_hold_short_long_and_session_change(self):
        self.frame(pressed=("b",))
        self.assertEqual(self.app.page, "timer")
        self.frame(pressed=("b",), held=("b",))
        self.frame(released=("b",), advance=799)
        self.assertIsNone(self.app.session["deadline"])
        self.frame(pressed=("b",), held=("b",))
        self.frame(released=("b",), advance=800)
        self.assertEqual(self.app.page, "presets")
        self.app.start("Sprint", 1, self.clock.ticks)
        self.frame(pressed=("b",), held=("b",))
        self.frame(released=("b",), advance=1000)
        self.assertEqual(self.app.page, "done")

    def test_completion_frame_ignores_buttons_intended_for_timer(self):
        for button in ("a", "b", "c", "up", "down"):
            with self.subTest(button=button):
                self.app.start("Sprint", 1, self.clock.ticks)
                self.frame(pressed=(button,), advance=1000)
                self.assertEqual(self.app.page, "done")
                self.assertEqual(self.app.session["remaining"], 0)
                self.assertTrue(self.app.celebrating(self.clock.ticks))

    def test_repeat_battery_cache_and_exit_led(self):
        self.frame(pressed=("down",), held=("down",))
        self.assertEqual(self.app.preset, 2)
        self.frame(held=("down",), advance=499)
        self.assertEqual(self.app.preset, 2)
        self.frame(held=("down",), advance=1)
        self.assertEqual(self.app.preset, 3)
        self.frame(held=("down",), advance=120)
        self.assertEqual(self.app.preset, 0)
        self.frame(advance=30000)
        self.assertEqual(self.badge.reads, 2)
        self.app.led_until = self.clock.ticks_add(self.clock.ticks, 1000)
        self.frame()
        self.assertGreater(self.badge.level, 0)
        self.controller.on_exit()
        self.assertEqual(self.badge.level, 0)

    def test_device_entrypoint_selects_hires_and_registers_exit(self):
        updates = []
        globals_ = {
            "badge": self.badge, "HIRES": 1, "VSYNC": 2, "screen": self.screen,
            "color": FakeColor(), "shape": FakeShape(), "brush": FakeBrush(),
            "font": FakeFont(), "run": updates.append,
            "BUTTON_A": "a", "BUTTON_B": "b", "BUTTON_C": "c",
            "BUTTON_UP": "up", "BUTTON_DOWN": "down",
        }
        entrypoint = os.path.join(os.path.dirname(__file__), "..", "tuftpulse",
                                  "__init__.py")
        result = runpy.run_path(entrypoint, init_globals=globals_)
        self.assertEqual(self.badge.display_mode, 3)
        self.assertEqual(len(updates), 1)
        self.assertTrue(callable(updates[0]))
        result["on_exit"]()
        self.assertEqual(self.badge.level, 0)

    def test_render_all_screens_and_alarm_states(self):
        def texts():
            return [op[1] for op in self.screen.operations if op[0] == "text"]

        self.frame()
        self.assertIn("Timer Presets", texts())
        self.app.page = "settings"
        self.app.prefs["theme"] = "latte"
        self.frame()
        self.assertIn("Buy Me A Coffee", texts())
        self.assertIn("On \u25cf", texts())
        self.app.prefs["seconds"] = False
        self.frame()
        self.assertIn("\u25cb Off", texts())
        self.app.prefs["seconds"] = True
        self.app.page = "edit"
        self.frame()
        self.assertIn("Edit Presets", texts())
        self.app.open_duration("custom", 0)
        self.app.time_error = True
        self.frame()
        self.assertIn("Set A Duration Above Zero", texts())
        self.app.page = "preset-duration"
        self.frame()
        self.assertIn("Sprint Duration", texts())
        self.app.page = "clock-alarm"
        self.app.values = [12, 34]
        self.app.field = 2
        self.app.alarm_enabled = False
        self.frame()
        self.assertIn("Alarm Off", texts())
        self.app.alarm_enabled = True
        self.frame()
        self.assertTrue(any("Daily At 12:34" in text for text in texts()))
        self.assertNotIn("Runs While App Is Open", texts())
        self.app.page = "coffee"
        self.frame()
        self.assertIn("Scan To Buy A Coffee", texts())
        self.assertIn("Keep It Going.", texts())
        self.assertIn("https://buymeacoffee.com/georgiosnikitas", texts())
        self.assertGreater(sum(op[0] == "rectangle" for op in self.screen.operations), 300)
        self.app.page = "clock"
        self.app.prefs["clock_alarm"] = {"minute": 754, "last_day": None}
        self.frame()
        self.assertIn("Alarm Ringing", texts())
        self.app.start("Focus", 60, self.clock.ticks)
        self.frame()
        self.assertIn("01:00", texts())
        self.app.prefs["seconds"] = False
        self.frame()
        self.assertIn("Min Left", texts())
        self.app.press("b", self.clock.ticks)
        self.frame()
        self.assertIn("Paused", texts())
        self.app.press("b", self.clock.ticks)
        self.frame(advance=60000)
        self.assertIn("Session Complete", texts())
        self.assertIn("+1m Focus", texts())


if __name__ == "__main__":
    unittest.main()
