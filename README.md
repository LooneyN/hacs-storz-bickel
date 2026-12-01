# Storz & Bickel for Home Assistant

> [!NOTE]
> **This is a fork of [nredd/hacs-storz-bickel](https://github.com/nredd/hacs-storz-bickel)**,
> maintained by [@LooneyN](https://github.com/LooneyN). It focuses on the **Venty**: devices that
> advertise as `S&B VY…` are detected ([upstream PR #43](https://github.com/nredd/hacs-storz-bickel/pull/43)),
> and it adds Venty features the original doesn't have yet — see
> [What this fork adds](#what-this-fork-adds). Please report issues with this fork
> [here](https://github.com/LooneyN/hacs-storz-bickel/issues).

A fully native Home Assistant integration for **Storz & Bickel Bluetooth vaporizers** —
control and monitor your device directly from Home Assistant over Bluetooth Low Energy.
No cloud, no companion app: 100% local.

Supported devices:

- **Volcano Hybrid** — fully validated against hardware (upstream)
- **Venty** — validated on a Venty with firmware V01.11 in this fork (see
  [Tested on hardware](#tested-on-hardware))
- **Veazy**, **Crafty / Crafty+** — community/reverse-engineered support, pending broader hardware
  validation

## Features

- **Heater** as a `climate` entity (heat/off + target temperature, live current temperature)
- **Pump** control (Volcano only)
- **Settings** (which appear depends on the model):
  - Display brightness (Volcano, Crafty: 0–100 %; Venty: levels 1–9)
  - Auto-shutoff timer (all), plus an on/off toggle (Volcano)
  - Boost temperature (Venty, Veazy, Crafty) and superboost temperature (Venty, Veazy)
  - Heater mode — off / normal / boost / superboost (Venty, Veazy)
  - Eco charging and eco voltage (Venty, Veazy)
  - Vibration (Volcano, Venty, Veazy)
- **Telemetry & metadata** (device dependent): chamber temperature, battery level and charge time,
  charging and "temperature reached" state (Venty, Veazy), total/heater runtime, hours/minutes of operation, serial number, firmware and Bluetooth firmware
  versions
- **Live state** via Bluetooth notifications (heating / pump), with automatic reconnect
- Local push — works great on a Raspberry Pi 5's built-in Bluetooth or via an ESPHome Bluetooth proxy
- Wenn Sie Deutsch sprechen, funktioniert es. <!-- codespell:ignore -->

See [`docs/user/`](docs/user/GETTING_STARTED.md) for setup, the full per-model entity table, and
automation/dashboard examples.

## What this fork adds

Compared to the original integration (v1.0.1):

| Change | Entity |
| --- | --- |
| Detects Venty units that advertise as `S&B VY…` (discovery and manual setup) | — |
| Charger connected | `binary_sensor` — Charging |
| Target temperature reached | `binary_sensor` — Temperature reached |
| Superboost offset (0–30 °C, on top of boost) | `number` — Superboost temperature |
| Heater mode off / normal / boost / superboost | `select` — Heater mode |
| Battery-friendly charging modes | `switch` — Eco charging, Eco voltage |
| Display brightness, levels 1–9 (Venty only) | `number` — Display brightness |
| **Fix:** vibration now uses the Venty's interface-settings command; the old status bit it toggled is the boost-visualization flag | `switch` — Vibration |
| The temperature sensor is _unavailable_ instead of a permanent _unknown_ when the firmware sends no live reading (Venty V01.11 never does) | `sensor` — Temperature |
| Climate entity uses the `native_` temperature API on Home Assistant 2026.11+ (no deprecation warnings) and keeps working on older versions | `climate` |

### Tested on hardware

On a Venty with firmware V01.11, Home Assistant 2026.11, every new entity was checked against the
device — writes confirmed by reading the value back from the Venty:

- **Read:** charging (plugging the charger in), temperature reached, heater mode (including mode
  changes made on the device itself), superboost temperature, display brightness, eco settings,
  vibration.
- **Write:** heater mode (off, normal, boost, superboost), display brightness, superboost
  temperature, eco charging, eco voltage, vibration.
- **Device behavior:** starting the heater straight into _boost_ from _off_ makes the Venty start in
  _normal_; switch to boost once it is heating.
- **Not yet confirmed:** auto-discovery via the `S&B VY*` Bluetooth matcher (manual setup works).
  Reports welcome.

The Venty's protocol is reverse-engineered: the new fields follow
[`szv99/storz-bickel-ble`](https://github.com/szv99/storz-bickel-ble) and
[`xythobuz/sb-py`](https://git.xythobuz.de/thomas/sb-py) and were checked on the device above.

## Requirements

- Home Assistant with a working Bluetooth adapter (e.g. Raspberry Pi 5 built-in Bluetooth) or an
  ESPHome Bluetooth proxy within range of the device.
- The device powered on and in range.

> **One connection at a time.** Storz & Bickel devices accept a single Bluetooth connection. While
> Home Assistant is connected, the Storz & Bickel phone/web app cannot connect to the device, and
> vice versa.

## Installation

### HACS (recommended)

1. Add `https://github.com/LooneyN/hacs-storz-bickel` as a custom repository in HACS / the
   Marketplace (category: _Integration_).
2. Install **Storz & Bickel**.
3. Restart Home Assistant.

> **Switching from the original?** Both repositories install into the same `storz_bickel` folder,
> and the Marketplace only lets one of them own it. Delete the Storz & Bickel device under
> **Settings → Devices & services**, uninstall `nredd/hacs-storz-bickel`, install this fork,
> restart, and add the device again. Home Assistant restores the previous entity IDs, so dashboards
> and automations keep working.

### Manual

Copy `custom_components/storz_bickel` into your Home Assistant `config/custom_components/` directory
and restart.

## Setup

Your device is auto-discovered when it is powered on and in range — Home Assistant shows a
_Discovered_ notification you can configure in one click. You can also add it manually via
**Settings → Devices & Services → Add Integration → Storz & Bickel** and pick it from the list of
nearby devices.

> **Reconnects on pump/step changes.** The pump failsafe, pump cooldown, and temperature-step
> options configure integration behavior (not the physical device), so changing one reloads the
> config entry — a brief BLE reconnect.

## Development

This project uses the [Astral](https://astral.sh) toolchain (`uv`, `ruff`, `ty`); `pyproject.toml`
is the single source of truth for dependencies and tooling.

```bash
uv sync --locked             # set up the environment
uv run ruff format --check . # formatting
uv run ruff check .          # lint
uv run ty check              # type-check
uv run pytest                # tests
```

`script/smoke` runs the full check + test suite, exactly as CI does. CI runs `script/smoke`
**inside the project's devcontainer image** (via [`devcontainers/ci`](https://github.com/devcontainers/ci)),
so local development and CI share one environment. Open the repo in the devcontainer (VS Code /
Codespaces) to get the same toolchain.

### Live BLE check (host-only)

`tests/live_ble.py` is a real-hardware check: it scans for a nearby Storz & Bickel device, connects
over BLE, reads its identity/state, and disconnects (it never actuates the heater or pump). Run it
from your **host** machine (not the devcontainer — a Linux container on macOS has no path to the
host's Bluetooth radio):

```bash
script/test-live
```

It is a plain script, **not** part of the pytest suite, on purpose: the
`pytest-homeassistant-custom-component` harness patches the platform to Linux, which forces `bleak`
onto the BlueZ backend and breaks real CoreBluetooth scanning on macOS. Running standalone keeps the
real platform backend. `uv` auto-syncs the normal project env. With no device in range it exits 0
(clean skip); it exits non-zero only if a device is found but the connect/read fails. On macOS, grant
your terminal/IDE the Bluetooth permission on first run.

## See also

This integration no longer bundles or auto-serves a Lovelace dashboard card. The companion card
now lives in its own HACS repository,
[`nredd/hacs-storz-bickel-card`](https://github.com/nredd/hacs-storz-bickel-card) — install it
separately (category: _Plugin_) if you want the custom `storz-bickel-card` dashboard card.

## Attribution

This integration was generated from the
[`jpawlowski/hacs.integration_blueprint`](https://github.com/jpawlowski/hacs.integration_blueprint)
template — a modernized Home Assistant integration blueprint, itself based on
[`ludeeus/integration_blueprint`](https://github.com/ludeeus/integration_blueprint).

The Volcano Hybrid BLE implementation is adapted from the MIT-licensed
[`Chuffnugget/volcano_integration`](https://github.com/Chuffnugget/volcano_integration), and the
multi-device GATT protocol details were referenced from
[`firsttris/reactive-volcano-app`](https://github.com/firsttris/reactive-volcano-app). See
[`NOTICE`](NOTICE) for details.

This fork's additional Venty protocol details (superboost, heater modes, charger, eco flags,
interface settings) were cross-checked against
[`szv99/storz-bickel-ble`](https://github.com/szv99/storz-bickel-ble) (MIT) and
[`xythobuz/sb-py`](https://git.xythobuz.de/thomas/sb-py); no code was copied from either.

Original integration by [Nicholas Redd (@nredd)](https://github.com/nredd); fork maintained by
[@LooneyN](https://github.com/LooneyN).

The changes in this fork were developed with the help of
[Claude](https://claude.ai) (Anthropic), an AI assistant, and tested by the maintainer on real
hardware. Commits made with Claude's help carry a `Co-Authored-By: Claude` trailer.

This project is not affiliated with or endorsed by Storz & Bickel GmbH.
