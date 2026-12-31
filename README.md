# TuftPulse for the Tufty 2350

[![CI workflow status on main](https://github.com/georgiosnikitas/tuftpulse/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/georgiosnikitas/tuftpulse/actions/workflows/ci.yml)
[![CodeQL workflow status on main](https://github.com/georgiosnikitas/tuftpulse/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/georgiosnikitas/tuftpulse/actions/workflows/codeql.yml)
[![Advanced Security enabled](https://img.shields.io/badge/Advanced%20Security-enabled-brightgreen)](https://github.com/georgiosnikitas/tuftpulse/security)
[![Release workflow status](https://github.com/georgiosnikitas/tuftpulse/actions/workflows/release.yml/badge.svg?event=push)](https://github.com/georgiosnikitas/tuftpulse/actions/workflows/release.yml)
[![Tests: unittest and MicroPython smoke test](https://img.shields.io/badge/Tests-unittest%20%2B%20MicroPython-blue)](tests/)
[![Hardware: Pimoroni Badgeware Tufty 2350](https://img.shields.io/badge/Hardware-Pimoroni%20Badgeware%20Tufty%202350-c51a4a)](https://shop.pimoroni.com/products/tufty-2350)
[![Programming language: Python (MicroPython)](https://img.shields.io/badge/Programming%20language-Python%20%28MicroPython%29-3776ab)](TuftPulse/)
[![Demo: HTML and JavaScript](https://img.shields.io/badge/Demo-HTML%20%2B%20JavaScript-e34f26)](demo/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)
[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-support-ffdd00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/georgiosnikitas)

<p align="center">
  <img src="docs/screenshot.jpg" width="640" alt="TuftPulse counting down a Focus session at 30:47 on a Tufty 2350, shown in the browser demo">
  <br>
  <sub>A running Focus countdown, captured from the <a href="demo/index.html">browser demo</a>.</sub>
</p>

A clock and a focus countdown for the [Pimoroni Tufty 2350](https://github.com/pimoroni/tufty2350) badge. Pick a preset, start the timer and let the badge keep the time while you work. The [browser demo](demo/index.html) is the design reference, and the app in [TuftPulse](TuftPulse) is its Badgeware port.

## Features

- **Clock** with the date, optional seconds and a daily alarm. A bell shows while an alarm is set and shakes when it rings.
- **Focus timer** with Sprint (15 min), Focus (45 min), Deep (2 h) and Custom presets. Every duration is editable.
- **Pause, resume or reset** a session, and look at the clock or the settings while it keeps counting down.
- **Session complete** screen with a celebration animation and an optional white LED alert, both for 10 seconds. The screen stays until you dismiss it.
- **Settings** for presets, time zone, seconds, alarm, LED alert and theme (Macchiato dark or Latte light), saved on the badge.

## Install

1. Run [Badgeware](https://badgewa.re/) v3 on the badge.
2. Download `tuftpulse-<tag>.zip` from the [latest release](https://github.com/georgiosnikitas/tuftpulse/releases/latest) and unzip it. Or use the [TuftPulse](TuftPulse) folder from a clone of this repository.
3. Connect the badge by USB and double-tap **RESET**. A disk named `Tufty2350` appears.
4. Copy the `TuftPulse` folder into the disk's `apps` folder, so the app sits at `/system/apps/TuftPulse`. If an older `apps/tuftpulse` folder is there, delete it first. Saved settings are kept.
5. Eject the disk safely. The badge restarts into the menu, where the app appears as **TuftPulse** with its pulse icon. HOME returns to the menu from the app.

## Controls

**UP** and **DOWN** choose a preset or a setting and adjust the selected time field (hold to repeat). On the other screens they do nothing. **A**, **B** and **C** do what the label above each button says:

| Screen | A | B | C |
| --- | --- | --- | --- |
| Presets | Clock | Start | Settings |
| Clock | Timer | Sec: show or hide the seconds | Settings |
| Timer | Clock | Tap to pause or resume. Hold 0.8 s and release to reset. | Settings |
| Session complete | Clock | Restart | Preset: end the session |
| Settings and its preset list | Back | Open, change or edit the selected row | |
| Time pickers: Custom, Presets, Clock Alarm | Back | Start or save | Field: next field |

## Settings

| Setting | What it does |
| --- | --- |
| Presets | Edit the four preset durations, up to 99 hours. |
| Time Zone | Device Local, UTC, UTC+1 to UTC+14, or UTC-1 to UTC-12. |
| Show Seconds | Show or hide the seconds. When hidden, the timer shows the whole minutes left. |
| Clock Alarm | Set a daily alarm time and switch it on or off. |
| Led Alarm | Rear LEDs at the end of a countdown: Pulse, Steady or Off. Changing it previews the LEDs. |
| Theme | Macchiato (dark) or Latte (light). |
| Buy Me A Coffee | A QR code and a link to support the project. |

## Good to know

- **Clock source.** Set or sync the badge clock first. Device Local shows it as is. UTC and the fixed UTC offsets assume it is set to UTC, as after Badgeware's NTP sync, and they do not follow daylight saving time.
- **The app must be open.** The countdown and the daily alarm run only while TuftPulse is open and the badge is awake. A running countdown is not restored after you leave the app or reset the badge.
- **LEDs and sound.** The four rear LEDs are white and there is no sound. The Clock Alarm always lights them, pulsing unless Led Alarm is Steady.
- **Demo and device.** The badge app is a separate redraw of the demo for the 320×240 screen, so its fonts, icons and animations are close to the screenshot but not pixel-identical.

## Try the demo

Open [demo/index.html](demo/index.html) in a browser. There is nothing to build or serve. Use the on-screen buttons or the keyboard: **↑** and **↓** for UP and DOWN, and **A**, **B** and **C** for the three buttons.

## Development

| Path | Contents |
| --- | --- |
| [TuftPulse](TuftPulse) | The Badgeware app: `__init__.py` (entry point), `tuftpulse_model.py` (state, rules and saved settings), `tuftpulse_ui.py` (rendering), `tuftpulse_device.py` (buttons and LEDs) and `icon.png` |
| [demo](demo) | The browser demo |
| [tests](tests) | Unit tests and a MicroPython smoke test |
| [docs](docs) | The README screenshot |

Run the tests from the repository root:

```sh
python3 -m unittest discover -s tests -v
micropython tests/micropython_smoke.py
```

The unit tests cover the model, the settings storage, the button and LED controller and the renderer against a mock display. The smoke test runs the app modules and every screen in MicroPython.

The launcher icon must stay a 24×24 PNG stored in a single `IDAT` chunk, or the stock menu cannot load it. A test guards this.

### Continuous integration and releases

| Workflow | Runs on | What it does |
| --- | --- | --- |
| [ci.yml](.github/workflows/ci.yml) | Pushes to `main`, pull requests | The unit tests on Python 3.10 and 3.15, the MicroPython smoke test, and a dependency review on pull requests. |
| [codeql.yml](.github/workflows/codeql.yml) | Pushes to `main`, pull requests | CodeQL `security-and-quality` scan of Python, JavaScript and the workflows. Results appear under **Security → Code scanning**. |
| [release.yml](.github/workflows/release.yml) | Tags `vX.Y.Z`, or a manual run on a tag | Runs both workflows above, then publishes `tuftpulse-<tag>.zip` (the `TuftPulse` folder and `LICENSE`), its SHA-256 checksum and a build-provenance attestation as a GitHub release. |

Dependabot updates the workflow actions weekly. To release, push a tag. To check a download, use the GitHub CLI:

```sh
git tag -a vX.Y.Z -m "TuftPulse vX.Y.Z" && git push origin vX.Y.Z
gh attestation verify tuftpulse-vX.Y.Z.zip --repo georgiosnikitas/tuftpulse
```

## License

[MIT](LICENSE) © Georgios Nikitas
