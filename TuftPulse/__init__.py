import time

from tuftpulse_model import App, PreferenceStore
from tuftpulse_device import DeviceController

badge.mode(HIRES | VSYNC)

from tuftpulse_ui import Renderer

app = App(time, PreferenceStore())
renderer = Renderer(screen, color, shape, brush, font)
controller = DeviceController(
    badge,
    {"a": BUTTON_A, "b": BUTTON_B, "c": BUTTON_C,
     "up": BUTTON_UP, "down": BUTTON_DOWN},
    app, renderer, time,
)


def on_exit():
    controller.on_exit()


run(controller.update)
