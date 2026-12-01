# Storz & Bickel for Home Assistant (Venty fork)

Control and monitor Storz & Bickel vaporizers from Home Assistant over Bluetooth. Everything runs
locally, no cloud and no app needed.

This is a fork of [nredd/hacs-storz-bickel](https://github.com/nredd/hacs-storz-bickel), maintained
by [@LooneyN](https://github.com/LooneyN). The original did not detect my Venty, so I fixed that
and added the Venty features that were still missing. Bugs and ideas for this fork go
[here](https://github.com/LooneyN/hacs-storz-bickel/issues).

## Supported devices

| Device | Status |
| --- | --- |
| Venty | Tested on firmware V01.11 in this fork |
| Volcano Hybrid | Tested on hardware by the original author |
| Veazy | Should work (same protocol as the Venty), not tested |
| Crafty / Crafty+ | Community support from the original, not tested |

## What you get

All devices:

- Heater as a `climate` entity: on/off and target temperature
- Heater switch and a "Heating" binary sensor
- Auto-shutoff timer
- Connection sensor
- Diagnostic sensors for serial number and firmware (disabled by default)

Venty and Veazy:

- Heater mode: off, normal, boost, superboost
- Boost and superboost temperature
- Battery level and a "Charging" sensor
- "Temperature reached" sensor
- Eco charging and eco voltage switches
- Vibration and Fahrenheit display switches
- Heater runtime counter
- Display brightness, levels 1 to 9 (Venty only)

Volcano Hybrid: pump control, display brightness, total runtime.
Crafty: battery, boost temperature, display brightness.

The full list per model is in [docs/user/CONFIGURATION.md](docs/user/CONFIGURATION.md).
The UI is available in English and German.

## Changes compared to the original

- Venty units that advertise as `S&B VY…` are now detected
  ([upstream PR #43](https://github.com/nredd/hacs-storz-bickel/pull/43)).
- New Venty/Veazy entities: heater mode, superboost temperature, charging, temperature reached,
  eco charging, eco voltage, display brightness.
- Vibration fix: the original switched a status bit that actually controls the boost display.
  The switch now uses the Venty's own vibration setting.
- The temperature sensor shows "unavailable" instead of a permanent "unknown" when the device
  sends no live temperature. The Venty with firmware V01.11 never does.
- The climate entity uses the new temperature API of Home Assistant 2026.11, so there are no
  deprecation warnings. Older Home Assistant versions keep working.

## Installation

1. In Home Assistant, open the Marketplace (HACS) and add
   `https://github.com/LooneyN/hacs-storz-bickel` as a custom repository, category
   "Integration".
2. Install "Storz & Bickel".
3. Restart Home Assistant.

Manual installation: copy `custom_components/storz_bickel` into your
`config/custom_components/` folder and restart.

### Switching from the original

Both versions use the same `storz_bickel` folder, and the Marketplace only lets one of them own
it. So:

1. Delete the Storz & Bickel device under **Settings → Devices & services**.
2. Uninstall `nredd/hacs-storz-bickel` in the Marketplace.
3. Install this fork and restart.
4. Add the device again.

Home Assistant restores the old entity IDs, so dashboards and automations keep working.

## Setup

Turn the device on and keep it near your Bluetooth adapter or an ESPHome Bluetooth proxy.
Home Assistant should show it as discovered. If not, add it under
**Settings → Devices & services → Add integration → Storz & Bickel** and pick it from the list.

Good to know:

- The device accepts only one Bluetooth connection at a time. While Home Assistant is connected,
  the official app can't connect, and the other way round.
- Starting the heater directly in boost mode from off makes the Venty start in normal mode.
  Switch to boost once it is heating.
- Changing the temperature step or the pump options reconnects the device briefly, because these
  settings belong to the integration, not to the device.

## Tested on hardware

Venty, firmware V01.11, Home Assistant 2026.11. Every value below was changed from Home
Assistant and then read back from the device:

- Heater mode (off, normal, boost, superboost), display brightness, superboost temperature,
  eco charging, eco voltage, vibration
- Read only: charging (plugging in the charger), temperature reached, mode changes made on the
  device itself

Not tested yet: automatic discovery through the `S&B VY*` Bluetooth name (adding the device
manually works). If you can test it, or have a Veazy, please open an issue.

## Development

The project uses `uv`, `ruff` and `ty`:

```bash
uv sync --locked
uv run ruff format --check .
uv run ruff check .
uv run ty check
uv run pytest
```

`script/smoke` runs all of these at once. `script/test-live` connects to a real device nearby and
reads its state without changing anything.

## Credits and license

MIT licensed, see [LICENSE](LICENSE). The original integration is by
[Nicholas Redd (@nredd)](https://github.com/nredd), who based the Volcano support on
[Chuffnugget/volcano_integration](https://github.com/Chuffnugget/volcano_integration) and the
protocol of the other devices on
[firsttris/reactive-volcano-app](https://github.com/firsttris/reactive-volcano-app). Details are
in [NOTICE](NOTICE).

The Venty additions in this fork were checked against
[szv99/storz-bickel-ble](https://github.com/szv99/storz-bickel-ble) and
[xythobuz/sb-py](https://git.xythobuz.de/thomas/sb-py). Only protocol details were used, no code.

The changes in this fork were written with the help of [Claude](https://claude.ai), an AI
assistant by Anthropic, and tested by me on my own Venty. Commits made with Claude's help say so
in a `Co-Authored-By` line.

Not affiliated with or endorsed by Storz & Bickel GmbH.
