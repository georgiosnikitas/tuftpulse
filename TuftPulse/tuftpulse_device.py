import math


class DeviceController:
    def __init__(self, badge, buttons, app, renderer, clock):
        self.badge = badge
        self.buttons = buttons
        self.app = app
        self.renderer = renderer
        self.clock = clock
        self.b_hold = None
        self.b_session = None
        self.battery = 0
        self.battery_at = None
        self.repeat_at = {"up": None, "down": None}

    def handle_input(self, now):
        for name in ("a", "c", "up", "down"):
            button = self.buttons[name]
            if self.badge.pressed(button):
                self.app.press(name, now)
                if name in self.repeat_at:
                    self.repeat_at[name] = self.clock.ticks_add(now, 500)
            elif name in self.repeat_at:
                repeat = self.repeat_at[name]
                if not self.badge.held(button):
                    self.repeat_at[name] = None
                elif repeat is not None and self.clock.ticks_diff(now, repeat) >= 0:
                    self.app.press(name, now)
                    self.repeat_at[name] = self.clock.ticks_add(now, 120)
        button = self.buttons["b"]
        if self.badge.pressed(button):
            if self.app.page == "timer":
                self.b_hold = now
                self.b_session = self.app.session
            else:
                self.app.press("b", now)
        if self.badge.released(button):
            if self.b_hold is not None and self.app.page == "timer" and self.app.session is self.b_session:
                self.app.press("reset" if self.clock.ticks_diff(now, self.b_hold) >= 800 else "b", now)
            self.b_hold = None
            self.b_session = None

    def update(self):
        now = self.clock.ticks_ms()
        previous_page = self.app.page
        self.app.tick(now)
        if self.app.page == previous_page:
            self.handle_input(now)
        else:
            self.b_hold = None
            self.b_session = None
            self.repeat_at["up"] = None
            self.repeat_at["down"] = None
        mode = self.app.led_mode(now)
        level = (1.0 if mode == "steady" else
                 0.08 + 0.92 * (0.5 - 0.5 * math.cos((now % 2300) * math.pi / 1150))
                 if mode == "pulse" else 0.0)
        self.badge.caselights(level)
        if self.battery_at is None or self.clock.ticks_diff(now, self.battery_at) >= 30000:
            self.battery = self.badge.battery_level()
            self.battery_at = now
        self.renderer.draw(self.app, now, self.battery)

    def on_exit(self):
        self.badge.caselights(0)
