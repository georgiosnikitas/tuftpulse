import math

from tuftpulse_model import NAMES, SETTINGS, alarm_time, duration_text, time_text

PALETTES = {
    "macchiato": {
        "bg": 0x24273a, "fg": 0xcad3f5, "muted": 0xb8c0e0,
        "mantle": 0x1e2030, "panel": 0x363a4f, "line": 0x494d64,
        "accent": 0xc6a0f6, "rose": 0xf5bde6, "cool": 0x8bd5ca,
        "focus": 0x8aadf4, "green": 0xa6da95,
    },
    "latte": {
        "bg": 0xeff1f5, "fg": 0x4c4f69, "muted": 0x5c5f77,
        "mantle": 0xe6e9ef, "panel": 0xccd0da, "line": 0xbcc0cc,
        "accent": 0x8839ef, "rose": 0xea76cb, "cool": 0x179299,
        "focus": 0x1e66f5, "green": 0x40a02b,
    },
}

QR = (
    "1fcd9f7f 104e3941 175d425d 175cc85d 17575f5d 105b7041 "
    "1fd5557f 001a2300 17c7ce7c 098f1ef1 0ce02930 1618512a "
    "12c6c80c 13af57f1 1ed2b9bc 1ca84102 0c59382c 123497f5 "
    "17d2f0b4 16179372 174849f7 00141d1f 1fc03b5c 105c6312 "
    "175109f7 1753512f 17537efe 1048954a 1fdf2a54"
)


class Renderer:
    def __init__(self, screen, color, shape, brush, font):
        self.screen = screen
        self.color = color
        self.shape = shape
        self.brush = brush
        self.screen.font = font.load("/system/assets/fonts/MonaSans-Medium.af")
        self.screen.antialias = self.screen.X2
        self.palettes = {}
        self.gradients = {}
        self.orbits = {}
        for theme, entries in PALETTES.items():
            palette = {}
            for name, value in entries.items():
                palette[name] = color.rgb(value >> 16, (value >> 8) & 255, value & 255)
            self.palettes[theme] = palette
            self.gradients[theme] = brush.gradient(
                brush.CONICAL, 160, 119, 160, 19,
                [(0.0, palette["accent"]), (0.25, palette["rose"]),
                 (0.5, palette["cool"]), (0.75, palette["focus"]),
                 (1.0, palette["accent"])])
            self.orbits[theme] = brush.gradient(
                brush.CONICAL, 160, 119, 160, 19,
                [(0.0, palette["accent"]), (0.25, palette["rose"]),
                 (0.5, palette["focus"]), (0.75, palette["cool"]),
                 (1.0, palette["accent"])])
        self.qr = tuple(int(row, 16) for row in QR.split())
        self.p = self.palettes["macchiato"]

    def pen(self, name):
        self.screen.pen = self.p[name]

    def rect(self, x, y, w, h, color, radius=0):
        self.pen(color)
        if radius:
            self.screen.shape(self.shape.rounded_rectangle(x, y, w, h, radius))
        else:
            self.screen.shape(self.shape.rectangle(x, y, w, h))

    def line(self, x1, y1, x2, y2, color, width=1):
        self.pen(color)
        self.screen.shape(self.shape.line(x1, y1, x2, y2, width))

    def circle(self, x, y, radius, color):
        self.pen(color)
        self.screen.shape(self.shape.circle(x, y, radius))

    def label(self, message, x, y, size, color="fg", align="left", max_width=None):
        self.pen(color)
        width, _ = self.screen.measure_text(message, size)
        while max_width is not None and width > max_width and size > 7:
            size -= 1
            width, _ = self.screen.measure_text(message, size)
        if align == "center":
            x -= width / 2
        elif align == "right":
            x -= width
        self.screen.text(message, int(x), int(y), size)

    def panel(self, x, y, w, h, selected=False, radius=8):
        self.rect(x, y, w, h, "accent" if selected else "line", radius)
        self.rect(x + 1, y + 1, w - 2, h - 2,
                  "mantle" if selected else "panel", max(1, radius - 1))

    def icon(self, kind, x, y, color="accent"):
        if kind == "logo":
            self.line(x - 10, y, x - 6, y, color, 1.5)
            self.line(x - 6, y, x - 3, y - 6, color, 1.5)
            self.line(x - 3, y - 6, x + 1, y + 7, color, 1.5)
            self.line(x + 1, y + 7, x + 4, y, color, 1.5)
            self.line(x + 4, y, x + 10, y, color, 1.5)
        elif kind in ("clock", "timer", "seconds", "paused", "done"):
            radius = 7 if kind in ("paused", "done") else 4.5
            self.pen(color)
            self.screen.shape(self.shape.arc(x, y, radius, radius + 1, 0, 360))
            if kind == "paused":
                self.line(x - 2, y - 3, x - 2, y + 3, color, 1.5)
                self.line(x + 2, y - 3, x + 2, y + 3, color, 1.5)
                return
            if kind == "done":
                self.line(x - 4, y, x - 1, y + 3, color, 1.5)
                self.line(x - 1, y + 3, x + 4, y - 3, color, 1.5)
                return
            self.line(x, y, x, y - 3, color, 1)
            self.line(x, y, x + 3, y + 1, color, 1)
            if kind == "timer":
                self.line(x - 2, y - 7, x + 2, y - 7, color, 1)
            elif kind == "seconds":
                self.line(x, y, x, y + 4, color, 1)
                self.circle(x, y, 0.6, color)
        elif kind == "presets":
            for dx in (-5, 1):
                for dy in (-5, 1):
                    self.rect(x + dx, y + dy, 4, 4, color, 1)
        elif kind == "focus":
            self.pen(color)
            self.screen.shape(self.shape.arc(x, y, 2, 3, 0, 360))
            for dx, dy in ((0, -6), (0, 6), (-6, 0), (6, 0)):
                self.circle(x + dx, y + dy, 1, color)
        elif kind == "deep":
            self.line(x - 4, y - 5, x + 4, y - 5, color, 1)
            self.line(x - 4, y + 5, x + 4, y + 5, color, 1)
            self.line(x - 3, y - 4, x + 3, y + 4, color, 1)
            self.line(x + 3, y - 4, x - 3, y + 4, color, 1)
        elif kind == "edit":
            self.line(x - 4, y + 4, x + 4, y - 4, color, 2)
            self.circle(x - 5, y + 5, 1, color)
        elif kind == "bell":
            self.pen(color)
            self.screen.shape(self.shape.arc(x, y, 3.5, 4.5, 270, 450))
            self.line(x - 5, y + 3, x + 5, y + 3, color, 1)
            self.circle(x, y + 5, 1, color)
        elif kind == "bellOff":
            self.icon("bell", x, y, color)
            self.line(x - 5, y - 5, x + 5, y + 5, color, 1)
        elif kind == "coffee":
            self.line(x - 4, y - 2, x - 3, y + 4, color, 1)
            self.line(x - 3, y + 4, x + 3, y + 4, color, 1)
            self.line(x + 3, y + 4, x + 4, y - 2, color, 1)
            self.line(x - 4, y - 2, x + 4, y - 2, color, 1)
            self.line(x + 4, y - 1, x + 6, y + 1, color, 1)
            self.line(x, y - 6, x, y - 4, color, 1)
        elif kind == "globe":
            self.pen(color)
            self.screen.shape(self.shape.arc(x, y, 5, 6, 0, 360))
            self.screen.shape(self.shape.arc(x, y, 2, 2.6, 0, 360))
            self.line(x - 5, y, x + 5, y, color, 1)
        elif kind == "settings":
            self.pen(color)
            self.screen.shape(self.shape.arc(x, y, 2, 3, 0, 360))
            for angle in range(0, 360, 45):
                radians = math.radians(angle)
                self.line(x + 3 * math.cos(radians), y + 3 * math.sin(radians),
                          x + 5 * math.cos(radians), y + 5 * math.sin(radians), color, 1.5)
        elif kind == "palette":
            self.pen(color)
            self.screen.shape(self.shape.arc(x, y, 4.5, 5.5, 30, 330))
            for dx, dy in ((-2, -2), (1, -3), (3, -1), (2, 2)):
                self.circle(x + dx, y + dy, 0.8, color)
        else:
            self.pen(color)
            self.screen.shape(self.shape.arc(x, y, 4, 5, 0, 360))
            self.circle(x, y, 1.5, color)

    def heading(self, app, battery):
        page = app.page
        headings = {
            "presets": ("Timer Presets", "presets"),
            "clock": ("Clock", "clock"),
            "timer": ((app.session["label"] + " Timer",
                       {"Sprint": "timer", "Focus": "focus", "Deep": "deep",
                        "Custom": "edit"}.get(app.session["label"], "timer"))
                      if app.session else ("Timer", "timer")),
            "done": ("Session Complete", "done"),
            "custom": ("Custom Duration", "timer"),
            "preset-duration": (NAMES[app.edit_row] + " Duration", "timer"),
            "settings": ("Settings", "settings"),
            "edit": ("Edit Presets", "edit"),
            "clock-alarm": ("Clock Alarm", "bell"),
            "coffee": ("Buy Me A Coffee", "coffee"),
        }
        title, icon = headings[page]
        self.rect(0, 0, 320, 23, "mantle")
        self.rect(0, 22, 320, 1, "line")
        self.icon("logo", 12, 11)
        self.label("TuftPulse", 23, 5, 10)
        title_width, _ = self.screen.measure_text(title, 10)
        title_x = 160 - (title_width + 18) / 2
        self.icon(icon, title_x + 5, 11)
        self.label(title, title_x + 14, 5, 10, max_width=123)
        self.rect(270, 8, 15, 8, "fg", 2)
        self.rect(271, 9, 13, 6, "mantle", 1)
        level_width = max(0, int(11 * battery / 100))
        if level_width:
            self.rect(272, 10, level_width, 4, "green")
        self.rect(285, 10, 2, 4, "fg")
        self.label("{}%".format(battery), 313, 5, 9, align="right")

    def footer(self, app):
        page = app.page
        labels = {
            "presets": ("Clock", "Start", "Settings"),
            "clock": ("Timer", "Sec", "Settings"),
            "timer": ("Clock", ("Resume" if app.session["deadline"] is None else "Pause")
                      + " \u00b7 Hold To Reset", "Settings") if app.session else ("", "", ""),
            "done": ("Clock", "Restart", "Preset"),
            "custom": ("Back", "Start", "Field"),
            "preset-duration": ("Back", "Save", "Field"),
            "settings": ("Back", ("Open", "Change", "Toggle", "Open", "Change", "Switch", "Open")[app.settings_row], ""),
            "edit": ("Back", "Edit", ""),
            "clock-alarm": ("Back", "Save", "Field"),
            "coffee": ("Back", "", ""),
        }[page]
        self.rect(0, 214, 320, 26, "mantle")
        self.rect(0, 214, 320, 1, "line")
        for i, label in enumerate(labels):
            if not label:
                continue
            x = (61, 160, 259)[i]
            size = 8
            width, _ = self.screen.measure_text(label, size)
            w = min(144 if i == 1 else 82, width + 10)
            self.panel(x - w / 2, 220, w, 14, i == 1, 7)
            self.label(label, x, 222, size, "fg" if i == 1 else "muted", "center", w - 6)

    def arrows(self, enabled=True):
        color = "muted" if enabled else "line"
        self.label("^", 309, 81, 13, color, "center")
        self.label("v", 309, 151, 13, color, "center")

    def presets(self, app):
        icons = ("timer", "focus", "deep", "edit")
        for i, name in enumerate(NAMES):
            x = 29 + (i % 2) * 137
            y = 49 + (i // 2) * 76
            self.panel(x, y, 123, 64, app.preset == i)
            self.icon(icons[i], x + 33, y + 19)
            self.label(name, x + 43, y + 13, 12, "muted")
            value = duration_text(app.prefs["preset_seconds"][i])
            self.label(value, x + 61.5, y + 33, 22 if len(value) <= 7 else 14,
                       align="center", max_width=115)
        self.arrows()

    def settings(self, app):
        alarm = app.prefs["clock_alarm"]
        zone = app.prefs["time_zone"]
        values = ("Edit >", "Device Local" if zone == "local" else zone,
                  "On \u25cf" if app.prefs["seconds"] else "\u25cb Off",
                  alarm_time(alarm["minute"]) if alarm else "Off",
                  app.prefs["alert"][0].upper() + app.prefs["alert"][1:],
                  app.prefs["theme"][0].upper() + app.prefs["theme"][1:], ">")
        icons = ("presets", "globe", "seconds", "clock", "bell", "palette", "coffee")
        for i, name in enumerate(SETTINGS):
            y = 29 + i * 26
            self.panel(29, y, 262, 23, app.settings_row == i, 6)
            self.icon(icons[i], 43, y + 11)
            self.label(name, 55, y + 5, 10)
            self.label(values[i], 281, y + 5, 10, "muted", "right", 95)
        self.arrows()

    def edit(self, app):
        for i, name in enumerate(NAMES):
            y = 46 + i * 36
            self.panel(29, y, 262, 30, app.edit_row == i, 7)
            self.icon(("timer", "focus", "deep", "edit")[i], 44, y + 15)
            self.label(name, 57, y + 8, 11)
            self.label(duration_text(app.prefs["preset_seconds"][i]) + " >", 280,
                       y + 8, 11, "muted", "right", 100)
        self.arrows()

    def wheels(self, app):
        alarm = app.page == "clock-alarm"
        count = 2 if alarm else 3
        limits = (24, 60) if alarm else (100, 60, 60)
        width = 95 if alarm else 61
        gap = 20 if alarm else 18
        left = (320 - (count * width + (count - 1) * gap)) / 2
        top = 48 if alarm else 48
        height = 80 if alarm else 92
        for i in range(count):
            x = left + i * (width + gap)
            self.panel(x, top, width, height, app.field == i, 8)
            value = app.values[i]
            self.label("{:02d}".format((value + 1) % limits[i]), x + width / 2,
                       top + 6, 12, "muted", "center")
            self.label("{:02d}".format(value), x + width / 2,
                       top + 25, 30 if alarm else 26, "fg", "center")
            self.label("{:02d}".format((value - 1) % limits[i]), x + width / 2,
                       top + height - 19, 12, "muted", "center")
            self.label(("Hr", "Min", "Sec")[i], x + width / 2,
                       top + height + 3, 9, "muted", "center")
            if i:
                self.label(":", x - gap / 2, top + 25, 24, "accent", "center")
        if alarm:
            self.panel(29, 148, 262, 25, app.field == 2, 7)
            self.icon("bell" if app.alarm_enabled else "bellOff", 47, 160)
            self.label("Alarm", 59, 154, 10)
            self.label("On" if app.alarm_enabled else "Off", 256, 154, 10, "muted", "right")
            self.rect(264, 155, 28, 12, "accent" if app.alarm_enabled else "line", 6)
            self.circle(286 if app.alarm_enabled else 270, 161, 4,
                        "bg" if app.alarm_enabled else "fg")
            minute = app.values[0] * 60 + app.values[1]
            parts = app.clock_parts()
            wait = (minute - parts[3] * 60 - parts[4]) % 1440 or 1440
            hint = ("Daily At {} \u00b7 Rings In {}h {}m".format(alarm_time(minute), wait // 60, wait % 60)
                    if app.alarm_enabled else "Alarm Off")
            self.label(hint, 160, 178, 9, "muted", "center", 250)
        else:
            duration = app.values[0] * 3600 + app.values[1] * 60 + app.values[2]
            summary = "Set A Duration Above Zero" if app.time_error else duration_text(duration)
            self.label(summary, 160, 168, 11, "rose" if app.time_error else "muted", "center")
        self.arrows()

    def ring(self, app, now):
        page = app.page
        clock = page == "clock"
        done = page == "done"
        session = app.session
        parts = app.clock_parts() if clock else None
        remaining = 0 if clock or done else app.remaining_seconds(now)
        sweep = (parts[5] * 6 if clock else 360 if done
                 else remaining / session["duration"] * 360)
        self.pen("line")
        self.screen.shape(self.shape.arc(160, 119, 77, 85, 0, 360))
        if sweep > 0:
            self.screen.pen = self.gradients[app.prefs["theme"]]
            self.screen.shape(self.shape.arc(160, 119, 77, 85, 0, min(360, sweep)))
            self.circle(160, 38, 3, "accent")
            angle = math.radians(sweep)
            self.circle(160 + 81 * math.sin(angle), 119 - 81 * math.cos(angle), 3, "focus")
        ringing = clock and app.active(app.clock_until, now)
        if not done and not ringing:
            self.pen("panel")
            self.screen.shape(self.shape.arc(160, 119, 120.5, 121.5, 0, 360))
        if ringing or app.celebrating(now):
            elapsed = app.effect_elapsed(now)
            angle = (elapsed % 5000) * 2 * math.pi / 5000
            orbit = self.orbits[app.prefs["theme"]]
            orbit.geometry(160, 119, 160 + 100 * math.sin(angle), 119 - 100 * math.cos(angle))
            self.screen.pen = orbit
            self.screen.shape(self.shape.arc(160, 119, 87, 90, 0, 360))
            phase = (elapsed % 2000) / 2000
            focus = PALETTES[app.prefs["theme"]]["focus"]
            self.screen.pen = self.color.rgb(focus >> 16, (focus >> 8) & 255,
                                             focus & 255, int(204 * (1 - phase) ** 2))
            self.screen.shape(self.shape.arc(160, 119, 89 + phase * 19, 90 + phase * 19, 0, 360))
        if clock:
            for i in range(60):
                angle = math.radians(i * 6)
                inner = 58 if i % 5 == 0 else 61
                self.line(160 + inner * math.sin(angle), 119 - inner * math.cos(angle),
                          160 + 63 * math.sin(angle), 119 - 63 * math.cos(angle),
                          "accent" if i % 5 == 0 else "line", 1)
            self.pen("line")
            self.screen.shape(self.shape.arc(160, 119, 54.5, 55.5, 0, 360))
            self.pen("accent")
            self.screen.shape(self.shape.arc(160, 119, 54.5, 55.5, 45, 225))
            self.pen("cool")
            self.screen.shape(self.shape.arc(160, 119, 54.5, 55.5, 225, 405))
            weekdays = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
            months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
                      "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
            self.label("{} {} {}".format(weekdays[parts[6]], parts[2], months[parts[1] - 1]),
                       160, 75, 11, "muted", "center")
            value = "{:02d}:{:02d}".format(parts[3], parts[4])
            self.label(value, 160, 91, 29, align="center")
            if app.prefs["seconds"]:
                self.label(":{:02d}".format(parts[5]), 160, 123, 17, "accent", "center")
            alarm = app.prefs["clock_alarm"]
            if alarm:
                self.label("Alarm Ringing" if ringing else "Alarm " + alarm_time(alarm["minute"]),
                           160, 147, 9, "rose" if ringing else "muted", "center")
        elif done:
            self.label("00:00", 160, 89, 27, align="center")
            self.icon("done", 160, 132, "cool")
            self.label("+" + duration_text(session["duration"]) + " " + session["label"],
                       160, 148, 10, "fg", "center")
        else:
            self.label(session["label"] + " \u00b7 " + duration_text(session["duration"]),
                       160, 77, 10, "muted", "center", 130)
            if app.prefs["seconds"]:
                self.label(time_text(remaining), 160, 99, 26, align="center", max_width=140)
            else:
                self.label(str((remaining + 59) // 60), 160, 87, 50, align="center", max_width=125)
                self.label("Min Left", 160, 142, 10, "muted", "center")
            if session["deadline"] is None:
                self.icon("paused", 160, 163, "accent")
                self.label("Paused", 160, 176, 9, "muted", "center")
            else:
                self.circle(160, 161, 2.2 + 0.8 * (0.5 + 0.5 * math.sin(now * math.pi / 800)), "accent")

    def coffee(self):
        self.panel(27, 38, 266, 151, False, 10)
        self.circle(87, 94, 34, "mantle")
        self.pen("line")
        self.screen.shape(self.shape.arc(87, 94, 33.5, 34.5, 0, 360))
        self.icon("coffee", 87, 87)
        self.line(70, 111, 104, 111, "muted", 1)
        self.rect(73, 90, 22, 15, "accent", 3)
        self.rect(95, 93, 7, 8, "accent", 3)
        self.line(78, 86, 78, 81, "cool", 1)
        self.line(78, 81, 81, 78, "cool", 1)
        self.line(85, 86, 85, 81, "cool", 1)
        self.line(85, 81, 88, 78, "cool", 1)
        self.circle(100, 80, 3, "rose")
        self.label("Fuel The Focus", 87, 117, 11, align="center", max_width=110)
        self.label("Enjoying TuftPulse?", 87, 136, 8, "muted", "center")
        self.label("A Coffee Helps", 87, 147, 8, "muted", "center")
        self.label("Keep It Going.", 87, 157, 8, "muted", "center")
        self.rect(169, 54, 115, 115, "fg", 2)
        self.screen.pen = self.color.rgb(255, 255, 255)
        self.screen.rectangle(171, 56, 111, 111)
        self.screen.pen = self.color.rgb(0, 0, 0)
        for y, row in enumerate(self.qr):
            for x in range(29):
                if row & (1 << (28 - x)):
                    self.screen.rectangle(183 + x * 3, 68 + y * 3, 3, 3)
        self.label("Scan To Buy A Coffee", 226, 170, 8, "muted", "center")
        self.label("https://buymeacoffee.com/georgiosnikitas", 160, 195, 8, "muted", "center")

    def draw(self, app, now, battery):
        self.p = self.palettes[app.prefs["theme"]]
        self.pen("bg")
        self.screen.clear()
        self.pen("panel")
        for y in range(27, 214, 10):
            for x in range(5, 320, 10):
                self.screen.put(x, y)
        if app.page == "presets":
            self.presets(app)
        elif app.page == "settings":
            self.settings(app)
        elif app.page == "edit":
            self.edit(app)
        elif app.page in ("custom", "preset-duration", "clock-alarm"):
            self.wheels(app)
        elif app.page == "coffee":
            self.coffee()
        else:
            self.ring(app, now)
            self.arrows(False)
        self.heading(app, battery)
        self.footer(app)
        if app.warning:
            self.panel(50, 25, 220, 19, True, 5)
            self.label(app.warning, 160, 29, 10, "rose", "center", 210)
