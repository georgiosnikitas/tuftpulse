import json
import os


NAMES = ("Sprint", "Focus", "Deep", "Custom")
SETTINGS = ("Presets", "Time Zone", "Show Seconds", "Clock Alarm",
            "Led Alarm", "Theme", "Buy Me A Coffee")
ZONES = (("local", "UTC") + tuple("UTC+{}".format(i) for i in range(1, 15))
         + tuple("UTC-{}".format(i) for i in range(1, 13)))
ALERTS = ("pulse", "steady", "off")
ALARM_MS = 10000
MAX_DURATION = 100 * 3600


def defaults():
    return {
        "preset_seconds": [900, 2700, 7200, 0],
        "seconds": True,
        "alert": "pulse",
        "theme": "macchiato",
        "time_zone": "local",
        "clock_alarm": None,
    }


def valid_preferences(data):
    if not isinstance(data, dict):
        return False
    durations = data.get("preset_seconds")
    if not isinstance(durations, list) or len(durations) != len(NAMES):
        return False
    if any(type(value) is not int or value < (0 if i == 3 else 1)
           or value >= MAX_DURATION for i, value in enumerate(durations)):
        return False
    alarm = data.get("clock_alarm")
    return (type(data.get("seconds")) is bool
            and data.get("alert") in ALERTS
            and data.get("theme") in ("macchiato", "latte")
            and data.get("time_zone") in ZONES
            and (alarm is None or (
                isinstance(alarm, dict)
                and type(alarm.get("minute")) is int
                and 0 <= alarm["minute"] < 1440
                and "last_day" in alarm
                and (alarm.get("last_day") is None
                     or isinstance(alarm.get("last_day"), str)))))


class PreferenceStore:
    def __init__(self, path="/state/tuftpulse.json"):
        self.path = path

    def load(self):
        try:
            with open(self.path, "r") as source:
                return json.load(source)
        except OSError as error:
            if error.args and error.args[0] == 2:
                return None
            raise

    def save(self, data):
        directory = self.path.rsplit("/", 1)[0]
        try:
            os.stat(directory)
        except OSError as error:
            if not error.args or error.args[0] != 2:
                raise
            os.mkdir(directory)
        with open(self.path, "w") as target:
            json.dump(data, target)
            target.flush()


def duration_text(seconds):
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    return " ".join("{}{}".format(value, unit)
                    for value, unit in ((hours, "h"), (minutes, "m"), (seconds, "s"))
                    if value) or "0s"


def time_text(seconds):
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    if hours:
        return "{:02d}:{:02d}:{:02d}".format(hours, minutes, seconds)
    return "{:02d}:{:02d}".format(minutes, seconds)


def alarm_time(minute):
    return "{:02d}:{:02d}".format(minute // 60, minute % 60)


class App:
    def __init__(self, clock, store):
        self.clock = clock
        self.store = store
        self.warning = ""
        try:
            saved = store.load()
            if saved is not None and not valid_preferences(saved):
                raise ValueError("Invalid preferences")
            self.prefs = saved if saved is not None else defaults()
        except (OSError, ValueError, TypeError) as error:
            print("TuftPulse: could not load preferences:", error)
            self.prefs = defaults()
            self.warning = "Could Not Load Settings"
        self.page = "presets"
        self.preset = 1
        self.settings_row = 0
        self.settings_return = "presets"
        self.edit_row = 0
        self.field = 1
        self.values = [0, 0, 0]
        self.time_error = False
        self.alarm_enabled = True
        self.session = None
        self.clock_until = None
        self.clock_started_at = None
        self.led_until = None

    def save(self):
        try:
            self.store.save(self.prefs)
        except OSError as error:
            print("TuftPulse: could not save preferences:", error)
            self.warning = "Could Not Save Settings"
        else:
            self.warning = ""

    def clock_parts(self):
        zone = self.prefs["time_zone"]
        offset = 0 if zone in ("local", "UTC") else int(zone[3:]) * 3600
        return self.clock.localtime(self.clock.time() + offset)

    def now(self):
        return self.clock.ticks_ms()

    def active(self, deadline, now):
        return deadline is not None and self.clock.ticks_diff(deadline, now) > 0

    def remaining_ms(self, now):
        if self.session is None:
            return 0
        deadline = self.session["deadline"]
        if deadline is None:
            return self.session["remaining"]
        return max(0, self.clock.ticks_diff(deadline, now))

    def remaining_seconds(self, now):
        return (self.remaining_ms(now) + 999) // 1000

    def start(self, label, duration, now):
        self.led_until = None
        self.session = {
            "label": label,
            "duration": duration,
            "remaining": duration * 1000,
            "deadline": self.clock.ticks_add(now, duration * 1000),
            "completion_until": None,
        }
        self.page = "timer"

    def open_duration(self, page, duration):
        self.values = [duration // 3600, (duration // 60) % 60, duration % 60]
        self.field = 1
        self.time_error = False
        self.page = page

    def end_session(self):
        self.led_until = None
        self.session = None
        self.page = "presets"

    def tick(self, now):
        if self.session and self.session["deadline"] is not None:
            deadline = self.session["deadline"]
            if self.clock.ticks_diff(now, deadline) >= 0:
                until = self.clock.ticks_add(deadline, ALARM_MS)
                self.led_until = until if self.active(until, now) else None
                self.session["completion_until"] = self.led_until
                self.session["completion_started_at"] = deadline
                self.session["deadline"] = None
                self.session["remaining"] = 0
                if self.page not in ("settings", "edit", "preset-duration", "clock-alarm", "coffee"):
                    self.page = "done"
        if self.clock_until is not None and not self.active(self.clock_until, now):
            self.clock_until = None
        if self.led_until is not None and not self.active(self.led_until, now):
            self.led_until = None
        if self.session and self.session["completion_until"] is not None:
            if not self.active(self.session["completion_until"], now):
                self.session["completion_until"] = None
        alarm = self.prefs["clock_alarm"]
        if alarm:
            parts = self.clock_parts()
            day = "{:04d}-{:02d}-{:02d}".format(parts[0], parts[1], parts[2])
            if parts[3] * 60 + parts[4] == alarm["minute"] and day != alarm["last_day"]:
                alarm["last_day"] = day
                self.save()
                self.clock_until = self.clock.ticks_add(now, ALARM_MS)
                self.clock_started_at = now

    def celebrating(self, now):
        return (self.page == "done" and self.session is not None
                and self.active(self.session["completion_until"], now))

    def effect_elapsed(self, now):
        if self.active(self.clock_until, now) and self.clock_started_at is not None:
            return max(0, self.clock.ticks_diff(now, self.clock_started_at))
        if self.celebrating(now):
            return max(0, self.clock.ticks_diff(
                now, self.session["completion_started_at"]))
        return 0

    def led_mode(self, now):
        if self.active(self.clock_until, now):
            return "steady" if self.prefs["alert"] == "steady" else "pulse"
        if self.active(self.led_until, now):
            return self.prefs["alert"]
        return "off"

    def change_setting(self, now):
        row = self.settings_row
        if row == 0:
            self.edit_row = 0
            self.page = "edit"
            return
        if row == 1:
            self.prefs["time_zone"] = ZONES[(ZONES.index(self.prefs["time_zone"]) + 1) % len(ZONES)]
        elif row == 2:
            self.prefs["seconds"] = not self.prefs["seconds"]
        elif row == 3:
            alarm = self.prefs["clock_alarm"]
            parts = self.clock_parts()
            minute = alarm["minute"] if alarm else parts[3] * 60 + parts[4]
            self.values = [minute // 60, minute % 60]
            self.field = 0
            self.alarm_enabled = True
            self.page = "clock-alarm"
            return
        elif row == 4:
            alert = ALERTS[(ALERTS.index(self.prefs["alert"]) + 1) % len(ALERTS)]
            self.prefs["alert"] = alert
            self.led_until = None if alert == "off" else self.clock.ticks_add(now, ALARM_MS)
        elif row == 5:
            self.prefs["theme"] = "latte" if self.prefs["theme"] == "macchiato" else "macchiato"
        elif row == 6:
            self.page = "coffee"
            return
        self.save()

    def save_alarm(self):
        if not self.alarm_enabled:
            self.prefs["clock_alarm"] = None
            self.clock_until = None
            self.clock_started_at = None
        else:
            minute = self.values[0] * 60 + self.values[1]
            old = self.prefs["clock_alarm"]
            parts = self.clock_parts()
            day = "{:04d}-{:02d}-{:02d}".format(parts[0], parts[1], parts[2])
            last_day = (old["last_day"] if old and old["minute"] == minute else
                        day if parts[3] * 60 + parts[4] == minute else None)
            self.prefs["clock_alarm"] = {"minute": minute, "last_day": last_day}
        self.save()
        self.page = "settings"

    def adjust(self, step):
        if self.page == "clock-alarm" and self.field == 2:
            self.alarm_enabled = not self.alarm_enabled
            return
        limits = (24, 60) if self.page == "clock-alarm" else (100, 60, 60)
        self.values[self.field] = (self.values[self.field] + step) % limits[self.field]
        self.time_error = False

    def press(self, key, now):
        previous = self.page
        self.tick(now)
        if self.page != previous:
            return
        if key in ("up", "down"):
            step = -1 if key == "up" else 1
            if self.page == "presets":
                self.preset = (self.preset + step) % len(NAMES)
            elif self.page == "settings":
                self.settings_row = (self.settings_row + step) % len(SETTINGS)
            elif self.page == "edit":
                self.edit_row = (self.edit_row + step) % len(NAMES)
            elif self.page in ("custom", "preset-duration", "clock-alarm"):
                self.adjust(-step)
            return
        if key == "reset" and self.page == "timer":
            self.end_session()
            return
        if self.page == "presets":
            if key == "a":
                self.page = "clock"
            elif key == "b":
                duration = self.prefs["preset_seconds"][self.preset]
                if self.preset == 3:
                    self.open_duration("custom", duration)
                else:
                    self.start(NAMES[self.preset], duration, now)
            elif key == "c":
                self.settings_return = self.page
                self.settings_row = 0
                self.page = "settings"
        elif self.page == "clock":
            if key == "a":
                self.page = "timer" if self.session else "presets"
            elif key == "b":
                self.prefs["seconds"] = not self.prefs["seconds"]
                self.save()
            elif key == "c":
                self.settings_return = self.page
                self.settings_row = 0
                self.page = "settings"
        elif self.page == "timer":
            if key == "a":
                self.page = "clock"
            elif key == "b":
                if self.session["deadline"] is None:
                    self.session["deadline"] = self.clock.ticks_add(now, self.session["remaining"])
                else:
                    self.session["remaining"] = self.remaining_ms(now)
                    self.session["deadline"] = None
            elif key == "c":
                self.settings_return = self.page
                self.settings_row = 0
                self.page = "settings"
        elif self.page == "done":
            if key == "a":
                self.led_until = None
                self.session = None
                self.page = "clock"
            elif key == "b":
                self.start(self.session["label"], self.session["duration"], now)
            elif key == "c":
                self.end_session()
        elif self.page == "settings":
            if key == "a":
                self.page = "done" if self.session and self.session["remaining"] == 0 else self.settings_return
            elif key == "b":
                self.change_setting(now)
        elif self.page == "edit":
            if key == "a":
                self.page = "settings"
            elif key == "b":
                self.open_duration("preset-duration", self.prefs["preset_seconds"][self.edit_row])
        elif self.page in ("custom", "preset-duration", "clock-alarm"):
            if key == "a":
                self.page = ("presets" if self.page == "custom" else
                             "settings" if self.page == "clock-alarm" else "edit")
            elif key == "c":
                self.field = (self.field + 1) % 3
            elif key == "b":
                if self.page == "clock-alarm":
                    self.save_alarm()
                else:
                    duration = self.values[0] * 3600 + self.values[1] * 60 + self.values[2]
                    if duration == 0 and not (self.page == "preset-duration" and self.edit_row == 3):
                        self.time_error = True
                    elif self.page == "preset-duration":
                        self.prefs["preset_seconds"][self.edit_row] = duration
                        self.save()
                        self.page = "edit"
                    else:
                        self.start("Custom", duration, now)
        elif self.page == "coffee" and key == "a":
            self.page = "settings"
