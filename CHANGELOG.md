# Changelog

## [1.1.0](https://github.com/LooneyN/hacs-storz-bickel/compare/v1.0.1...v1.1.0) (2026-12-01)

First release of the [LooneyN fork](https://github.com/LooneyN/hacs-storz-bickel). Tested on a Venty with firmware V01.11.

### Features

* Detect Venty units that advertise as `S&B VY…`, both in manual setup and through a new Bluetooth matcher ([d0bb48a](https://github.com/LooneyN/hacs-storz-bickel/commit/d0bb48a)) ([a5b39d0](https://github.com/LooneyN/hacs-storz-bickel/commit/a5b39d0))
* Heater mode select for Venty and Veazy: off, normal, boost, superboost ([b162923](https://github.com/LooneyN/hacs-storz-bickel/commit/b162923))
* Superboost temperature and Venty display brightness (levels 1 to 9) ([7298544](https://github.com/LooneyN/hacs-storz-bickel/commit/7298544))
* Charging and "Temperature reached" binary sensors ([7b2d21b](https://github.com/LooneyN/hacs-storz-bickel/commit/7b2d21b))
* Eco charging and eco voltage switches ([a443f79](https://github.com/LooneyN/hacs-storz-bickel/commit/a443f79))
* The temperature sensor is unavailable instead of "unknown" while the device sends no live temperature ([42c6111](https://github.com/LooneyN/hacs-storz-bickel/commit/42c6111))
* English and German translations for all new entities ([28207c8](https://github.com/LooneyN/hacs-storz-bickel/commit/28207c8)) ([166d4f4](https://github.com/LooneyN/hacs-storz-bickel/commit/166d4f4))

### Bug Fixes

* Vibration switch on Venty and Veazy now changes the real vibration setting. Before, it toggled the boost display flag ([b76f059](https://github.com/LooneyN/hacs-storz-bickel/commit/b76f059))
* Climate entity uses the `native_` temperature API on Home Assistant 2026.11 and newer, so the deprecation warnings are gone. Older versions keep working ([847360d](https://github.com/LooneyN/hacs-storz-bickel/commit/847360d)) ([e82fc6c](https://github.com/LooneyN/hacs-storz-bickel/commit/e82fc6c))

### Documentation

* New README for the fork, updated entity table, issue templates pointing to the fork ([0995cdb](https://github.com/LooneyN/hacs-storz-bickel/commit/0995cdb)) ([6a2d8fd](https://github.com/LooneyN/hacs-storz-bickel/commit/6a2d8fd)) ([156e821](https://github.com/LooneyN/hacs-storz-bickel/commit/156e821))

## [1.0.1](https://github.com/nredd/hacs-storz-bickel/compare/v1.0.0...v1.0.1) (2026-07-14)


### Bug Fixes

* retry connect once on stale GATT cache (BleakCharacteristicNotFoundError) ([#29](https://github.com/nredd/hacs-storz-bickel/issues/29)) ([1110881](https://github.com/nredd/hacs-storz-bickel/commit/1110881b20dd3a659fb37e441b64aee5aaa75f2d))
