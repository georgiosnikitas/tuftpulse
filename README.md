# TuftPulse

TuftPulse is a clock and focus countdown for the Pimoroni Tufty 2350. The
interactive browser reference is in `demo/`; the device app is in
`tuftpulse/`.

## Install

1. Install [Badgeware](https://badgewa.re/) v3 on the Tufty 2350.
2. Connect the badge over USB and double-tap RESET to mount its drive.
3. Copy the `tuftpulse` folder from this repository into the badge's
   `/apps` folder, preserving the files inside it.
4. Eject the drive, reset the badge and launch **Tuftpulse** from the menu.
   HOME returns to the Badgeware launcher.

See the [Badgeware app guide](https://badgewa.re/docs/introduction/your-first-app.md)
for details. The app uses the v3 high-resolution display, vector fonts and
gradient brushes.

## Use

- **A, B and C** perform the actions displayed above their buttons. Up and
  Down select an item or adjust the selected time field; hold either to repeat.
- Choose Sprint, Focus or Deep and press B to start. Choose Custom to set a
  duration first. In the timer, tap B to pause/resume or hold B for at least
  800 ms and release to reset.
- In Settings, edit the four preset durations, time zone, seconds display,
  daily clock alarm, rear LED alert and theme. B activates the selected row;
  C changes fields in the time and alarm editors. Changes are saved on the
  device. A visible warning indicates if settings cannot be loaded or saved.
- The timer continues when viewing the clock or settings. Its completion screen
  remains until dismissed or restarted; its animated celebration and LED alert
  last ten seconds from the countdown deadline.

## Time and hardware behavior

Set or sync the Badgeware clock before using TuftPulse. **Device Local** reads
the device clock as set. UTC and the fixed UTC offsets assume the device clock
is set to UTC, as it is after Badgeware's NTP sync; if it is set to local time
instead, those offset displays will be relative to that local time. Fixed
offsets do not adjust automatically for daylight saving time. Badgeware's
built-in Clock app can set the device clock to local time, so check the clock
source again after using that app.

The daily clock alarm and countdown run only while TuftPulse is open and the
badge is powered and awake; they do not wake the badge. A running countdown is
not restored after leaving the app or resetting the badge. The hardware has
four **white** rear LEDs, not RGB LEDs, and no sound alert is provided. Clock
alarm LEDs pulse even when the timer LED setting is Off, matching the demo.

The device UI is a separate Badgeware redraw of the demo for the physical
320×240 screen; it is not the HTML page running on the badge. It ports the
screens, labels, colors and interactions, but device fonts, hand-drawn icons
and animations are approximations rather than pixel-identical copies of the
browser graphics. Rendering, button feel, LED brightness and final parity
still need verification on a real Tufty 2350.

## Tests

From the repository root:

```sh
python3 -m unittest discover -s tests -v
micropython tests/micropython_smoke.py
```

The first command tests the model, storage, hardware controller and mocked
renderer. The second runs the app modules and screen paths in a local
MicroPython interpreter; neither replaces testing on the physical badge.
