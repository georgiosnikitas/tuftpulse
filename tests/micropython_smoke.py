import sys

sys.path.insert(0, "TuftPulse")

from tuftpulse_model import App
from tuftpulse_ui import Renderer
from tuftpulse_device import DeviceController


class Clock:
    def ticks_ms(self):
        return 0

    def ticks_add(self, ticks, delta):
        return ticks + delta

    def ticks_diff(self, a, b):
        return a - b

    def time(self):
        return 0

    def localtime(self, epoch):
        return (2026, 1, 1, 12, 34, 30, 3, 1)


class Store:
    def load(self):
        return None

    def save(self, data):
        pass


class Screen:
    X2 = 2

    def shape(self, value):
        pass

    def rectangle(self, x, y, w, h):
        pass

    def put(self, x, y):
        pass

    def text(self, message, x, y, size):
        pass

    def clear(self):
        pass

    def measure_text(self, message, size):
        return len(message) * size // 2, size


class Shape:
    def rectangle(self, *args):
        return args

    rounded_rectangle = rectangle
    circle = rectangle
    arc = rectangle
    line = rectangle


class Color:
    def rgb(self, *args):
        return args


class Brush:
    CONICAL = 1

    def gradient(self, *args):
        return Gradient()


class Gradient:
    def geometry(self, *args):
        pass


class Font:
    def load(self, path):
        return path


class Badge:
    def pressed(self, button):
        return False

    def released(self, button):
        return False

    def held(self, button):
        return False

    def caselights(self, level):
        pass

    def battery_level(self):
        return 75


clock = Clock()
app = App(clock, Store())
renderer = Renderer(Screen(), Color(), Shape(), Brush(), Font())
controller = DeviceController(
    Badge(), {"a": 1, "b": 2, "c": 3, "up": 4, "down": 5},
    app, renderer, clock)
for theme in ("macchiato", "latte"):
    app.prefs["theme"] = theme
    for page in ("presets", "settings", "edit", "custom", "preset-duration", "coffee"):
        app.page = page
        if page in ("custom", "preset-duration"):
            app.values = [0, 0, 0]
        renderer.draw(app, 0, 75)
    app.page = "clock-alarm"
    app.values = [12, 34]
    renderer.draw(app, 0, 75)
    app.page = "clock"
    app.prefs["clock_alarm"] = {"minute": 754, "last_day": None}
    controller.update()
    app.start("Focus", 60, 0)
    controller.update()
    app.prefs["seconds"] = False
    controller.update()
    app.press("b", 0)
    controller.update()
    app.start("Focus", 1, 0)
    app.tick(1000)
    renderer.draw(app, 1000, 75)
print("MicroPython model, controller and all screens passed")
