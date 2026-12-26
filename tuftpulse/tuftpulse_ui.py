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

# Mona Sans puts the middle of its capitals 0.683 of the size below the text origin.
CAP_MIDDLE = 0.683

# (position in the 2 s cycle, degrees): the bell shakes, then rests.
BELL_SHAKE = ((0, 0), (0.12, 14), (0.22, -14), (0.32, 14), (0.42, -14), (0.55, 0), (1, 0))

# Zig-zag steam over the coffee cup, as offsets from one steam column's base.
STEAM = ((0, -1.3), (-2, -4.3), (0, -7.3), (2, -10.3), (0, -13.3))


def bell_tilt(elapsed):
    """The bell's tilt in degrees, eased between the shake keys, for milliseconds into the ring."""
    phase = (elapsed % 2000) / 2000
    start, from_angle = BELL_SHAKE[0]
    for end, to_angle in BELL_SHAKE[1:]:
        if phase <= end:
            break
        start, from_angle = end, to_angle
    progress = (phase - start) / (end - start)
    return from_angle + (to_angle - from_angle) * progress * progress * (3 - 2 * progress)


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

    def label(self, message, x, y, size, color="fg", align="left", max_width=None, middle=False):
        """Draw text and return its width; y is the text top, or the middle of its capitals if middle is set."""
        self.pen(color)
        width, _ = self.screen.measure_text(message, size)
        while max_width is not None and width > max_width and size > 7:
            size -= 1
            width, _ = self.screen.measure_text(message, size)
        if align == "center":
            x -= width / 2
        elif align == "right":
            x -= width
        if middle:
            y = round(y - size * CAP_MIDDLE)
        self.screen.text(message, int(x), int(y), size)
        return width

    def panel(self, x, y, w, h, selected=False, radius=8):
        self.rect(x, y, w, h, "accent" if selected else "line", radius)
        self.rect(x + 1, y + 1, w - 2, h - 2,
                  "mantle" if selected else "panel", max(1, radius - 1))

    def turn(self, x, y, dx, dy, degrees):
        """The point (dx, dy) away from (x, y), turned clockwise about (x, y)."""
        radians = math.radians(degrees)
        sin, cos = math.sin(radians), math.cos(radians)
        return x + dx * cos - dy * sin, y + dx * sin + dy * cos

    def icon(self, kind, x, y, color="accent", tilt=0):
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
            self.screen.shape(self.shape.arc(x, y, 3.5, 4.5, 270 + tilt, 450 + tilt))
            left = self.turn(x, y, -5, 3, tilt)
            right = self.turn(x, y, 5, 3, tilt)
            self.line(left[0], left[1], right[0], right[1], color, 1)
            clapper = self.turn(x, y, 0, 5, tilt)
            self.circle(clapper[0], clapper[1], 1, color)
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
        self.label("TuftPulse", 23, 11.5, 11, middle=True)
        title_width, _ = self.screen.measure_text(title, 11)
        title_x = 160 - (title_width + 18) / 2
        self.icon(icon, title_x + 5, 11)
        self.label(title, title_x + 14, 11.5, 11, max_width=123, middle=True)
        self.rect(270, 8, 15, 8, "fg", 2)
        self.rect(271, 9, 13, 6, "mantle", 1)
        level_width = max(0, int(11 * battery / 100))
        if level_width:
            self.rect(272, 10, level_width, 4, "green")
        self.rect(285, 10, 2, 4, "fg")
        self.label("{}%".format(battery), 313, 11.5, 10, align="right", middle=True)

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
            width, _ = self.screen.measure_text(label, 11)
            w = min(150 if i == 1 else 86, width + 14)
            self.panel(x - w / 2, 218, w, 18, i == 1, 9)
            self.label(label, x, 227, 11, "fg" if i == 1 else "muted", "center", w - 8, True)

    def arrow(self, y, direction, enabled):
        """A round button with a chevron; direction is -1 for up and 1 for down."""
        x = 306
        if enabled:
            self.circle(x, y, 9, "line")
            self.circle(x, y, 8, "panel")
        else:
            self.pen("line")
            self.screen.shape(self.shape.arc(x, y, 8, 9, 0, 360))
        color = "muted" if enabled else "line"
        tip = y + 2 * direction
        base = y - 2 * direction
        self.line(x - 4, base, x, tip, color, 1.8)
        self.line(x, tip, x + 4, base, color, 1.8)
        self.circle(x, tip, 0.9, color)

    def arrows(self, enabled=True):
        self.arrow(77, -1, enabled)
        self.arrow(167, 1, enabled)

    def presets(self, app):
        icons = ("timer", "focus", "deep", "edit")
        for i, name in enumerate(NAMES):
            x = 29 + (i % 2) * 137
            y = 49 + (i // 2) * 76
            self.panel(x, y, 123, 64, app.preset == i)
            name_width, _ = self.screen.measure_text(name, 13)
            left = x + 61.5 - (name_width + 14) / 2
            self.icon(icons[i], left + 5, y + 19)
            self.label(name, left + 14, y + 19, 13, "muted", middle=True)
            value = duration_text(app.prefs["preset_seconds"][i])
            self.label(value, x + 61.5, y + 41.5, 24 if len(value) <= 7 else 16,
                       align="center", max_width=115, middle=True)
        self.arrows()

    def seconds_pill(self, enabled, selected, y):
        """The Show Seconds value: a pill holding On or Off and a filled or hollow dot."""
        word = "On" if enabled else "Off"
        word_width, _ = self.screen.measure_text(word, 13)
        width = word_width + 22
        left = 283 - width
        self.panel(left, y - 8.5, width, 17, selected, 8.5)
        if enabled:
            self.label(word, left + 6, y, 13, "muted", middle=True)
            self.circle(left + width - 9, y, 3, "muted")
        else:
            self.pen("muted")
            self.screen.shape(self.shape.arc(left + 9, y, 2, 3, 0, 360))
            self.label(word, left + width - 6, y, 13, "muted", "right", middle=True)

    def settings(self, app):
        alarm = app.prefs["clock_alarm"]
        zone = app.prefs["time_zone"]
        values = ("Edit >", "Device Local" if zone == "local" else zone, None,
                  alarm_time(alarm["minute"]) if alarm else "Off",
                  app.prefs["alert"][0].upper() + app.prefs["alert"][1:],
                  app.prefs["theme"][0].upper() + app.prefs["theme"][1:], ">")
        icons = ("presets", "globe", "seconds", "clock", "bell", "palette", "coffee")
        for i, name in enumerate(SETTINGS):
            y = 29 + i * 26
            selected = app.settings_row == i
            self.panel(29, y, 262, 23, selected, 6)
            self.icon(icons[i], 43, y + 11.5)
            self.label(name, 55, y + 11.5, 13, middle=True)
            if i == 2:
                self.seconds_pill(app.prefs["seconds"], selected, y + 11.5)
            else:
                self.label(values[i], 281, y + 11.5, 13, "muted", "right", 95, True)
        self.arrows()

    def edit(self, app):
        for i, name in enumerate(NAMES):
            y = 46 + i * 36
            self.panel(29, y, 262, 30, app.edit_row == i, 7)
            self.icon(("timer", "focus", "deep", "edit")[i], 44, y + 15)
            self.label(name, 57, y + 15, 13, middle=True)
            self.label(duration_text(app.prefs["preset_seconds"][i]) + " >", 280,
                       y + 15, 13, "muted", "right", 100, True)
        self.arrows()

    def wheels(self, app):
        alarm = app.page == "clock-alarm"
        count = 2 if alarm else 3
        limits = (24, 60) if alarm else (100, 60, 60)
        width = 95 if alarm else 61
        gap = 20 if alarm else 18
        left = (320 - (count * width + (count - 1) * gap)) / 2
        top = 46 if alarm else 48
        height = 80 if alarm else 92
        mid = top + height / 2
        for i in range(count):
            x = left + i * (width + gap)
            center = x + width / 2
            self.panel(x, top, width, height, app.field == i, 8)
            value = app.values[i]
            self.label("{:02d}".format((value + 1) % limits[i]), center,
                       top + height * 0.156, 20, "muted", "center", middle=True)
            self.label("{:02d}".format(value), center, mid, 32 if alarm else 28,
                       "fg", "center", middle=True)
            self.label("{:02d}".format((value - 1) % limits[i]), center,
                       top + height * 0.844, 20, "muted", "center", middle=True)
            self.label(("Hr", "Min", "Sec")[i], center, top + height + 9, 12,
                       "muted", "center", middle=True)
            if i:
                self.label(":", x - gap / 2, mid - 2, 28 if alarm else 24,
                           "accent", "center", middle=True)
        if alarm:
            enabled = app.alarm_enabled
            self.panel(29, 147, 262, 27, app.field == 2, 7)
            self.icon("bell" if enabled else "bellOff", 47, 160.5)
            self.label("Alarm", 59, 160.5, 13, middle=True)
            self.label("On" if enabled else "Off", 243, 160.5, 12,
                       "fg" if enabled else "muted", "right", middle=True)
            self.rect(249, 153, 31, 15, "accent" if enabled else "line", 7.5)
            self.circle(272.25 if enabled else 256.75, 160.5, 5.75, "bg" if enabled else "fg")
            minute = app.values[0] * 60 + app.values[1]
            parts = app.clock_parts()
            wait = (minute - parts[3] * 60 - parts[4]) % 1440 or 1440
            hint = ("Daily At {} \u00b7 Rings In {}h {}m".format(alarm_time(minute), wait // 60, wait % 60)
                    if enabled else "Alarm Off")
            self.label(hint, 160, 184, 12, "muted", "center", 250, True)
        else:
            duration = app.values[0] * 3600 + app.values[1] * 60 + app.values[2]
            summary = "Set A Duration Above Zero" if app.time_error else duration_text(duration)
            self.label(summary, 160, 171, 13, "rose" if app.time_error else "muted",
                       "center", middle=True)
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
                self.alarm_status(app, alarm, ringing, now)
        elif done:
            self.label("00:00", 160, 89, 27, align="center")
            self.icon("done", 160, 132, "cool")
            self.label("+" + duration_text(session["duration"]) + " " + session["label"],
                       160, 154.8, 12, "fg", "center", middle=True)
        else:
            self.label(session["label"] + " \u00b7 " + duration_text(session["duration"]),
                       160, 83.8, 11, "muted", "center", 130, True)
            if app.prefs["seconds"]:
                self.label(time_text(remaining), 160, 99, 26, align="center", max_width=140)
            else:
                self.label(str((remaining + 59) // 60), 160, 87, 50, align="center", max_width=125)
                self.label("Min Left", 160, 148.8, 11, "muted", "center", middle=True)
            if session["deadline"] is None:
                self.icon("paused", 160, 163, "accent")
                self.label("Paused", 160, 182, 11, "muted", "center", middle=True)
            else:
                self.circle(160, 161, 2.2 + 0.8 * (0.5 + 0.5 * math.sin(now * math.pi / 800)), "accent")

    def alarm_status(self, app, alarm, ringing, now):
        """The bell and alarm text under the clock; while ringing they sit in a rose pill and the bell shakes."""
        message = "Alarm Ringing" if ringing else "Alarm " + alarm_time(alarm["minute"])
        color = "fg" if ringing else "muted"
        text_width, _ = self.screen.measure_text(message, 11)
        left = 160 - (text_width + 15) / 2
        if ringing:
            self.rect(left - 7, 142, text_width + 29, 18, "rose", 9)
            self.rect(left - 6, 143, text_width + 27, 16, "mantle", 8)
        self.icon("bell", left + 5, 151, color, bell_tilt(app.effect_elapsed(now)) if ringing else 0)
        self.label(message, left + 15, 151, 11, color, middle=True)

    def heart(self, x, y):
        """A small heart centred near (x, y): two lobes over a point built from shrinking rows."""
        self.circle(x - 2.4, y - 2.2, 2.8, "rose")
        self.circle(x + 2.4, y - 2.2, 2.8, "rose")
        for row in range(7):
            half = 5.2 * (1 - row / 6.6)
            self.rect(x - half, y - 2.2 + row, half * 2, 1, "rose")

    def coffee_art(self, x, y):
        """The cup illustration centred on (x, y), following the demo's drawing."""
        self.circle(x, y, 25.5, "line")
        self.circle(x, y, 24.8, "panel")
        self.line(x - 20.7, y + 19.3, x + 20.7, y + 19.3, "focus", 1.5)
        self.rect(x - 13.4, y + 2, 24.1, 16.7, "focus", 8)
        self.rect(x - 13.4, y + 2, 24.1, 8.4, "focus")
        self.rect(x - 12, y + 3.4, 21.3, 13.9, "accent", 6.5)
        self.rect(x - 12, y + 3.4, 21.3, 7, "accent")
        self.pen("accent")
        self.screen.shape(self.shape.arc(x + 14, y + 8.7, 3, 5, 0, 180))
        for dy in (4.7, 12.7):
            self.line(x + 10, y + dy, x + 14, y + dy, "accent", 2)
        for dx in (-6, 1.3):
            for (x1, y1), (x2, y2) in zip(STEAM, STEAM[1:]):
                self.line(x + dx + x1, y + y1, x + dx + x2, y + y2, "cool", 1.5)
        self.heart(x + 16, y - 9.3)
        for dx, dy, arm in ((-20.7, -7.7, 3), (22.7, 4, 2.7)):
            self.line(x + dx - arm, y + dy, x + dx + arm, y + dy, "focus", 1.5)
            self.line(x + dx, y + dy - arm, x + dx, y + dy + arm, "focus", 1.5)

    def coffee(self):
        self.panel(22, 35, 276, 153, True, 10)
        self.coffee_art(97, 79.5)
        self.label("Fuel The Focus", 97, 118.5, 16, align="center", max_width=122, middle=True)
        for i, text in enumerate(("Enjoying TuftPulse?", "A Coffee Helps", "Keep It Going.")):
            self.label(text, 97, 134.5 + 14 * i, 12, "muted", "center", 122, True)
        self.rect(169, 47, 115, 115, "line", 2)
        self.screen.pen = self.color.rgb(255, 255, 255)
        self.screen.rectangle(170, 48, 113, 113)
        self.screen.pen = self.color.rgb(0, 0, 0)
        for y, row in enumerate(self.qr):
            for x in range(29):
                if row & (1 << (28 - x)):
                    self.screen.rectangle(183 + x * 3, 61 + y * 3, 3, 3)
        self.label("Scan To Buy A Coffee", 226.5, 171, 12, "muted", "center", 113, True)
        width = self.label("https://buymeacoffee.com/georgiosnikitas", 160, 198, 12, "accent", "center", 250, True)
        self.rect(160 - width / 2, 203, width, 1, "accent")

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
            self.label(app.warning, 160, 34.5, 11, "rose", "center", 208, True)
