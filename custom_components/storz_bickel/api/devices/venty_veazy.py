"""Venty and Veazy protocol adapter.

Both devices speak the same framed protocol over a single control characteristic:
a 20-byte frame ``[cmd, mask, ...payload]`` is written, and the device answers
with a notification whose first byte echoes the command. Status, extended data
(lifetime counters), and device identity are each separate commands.

This map is reverse-engineered from the ``firsttris/reactive-volcano-app`` web
app, cross-checked against ``szv99/storz-bickel-ble`` and ``xythobuz/sb-py``, and
validated on a Venty with firmware V01.11 (see the README for what was tested).
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from custom_components.storz_bickel.api import const as c
from custom_components.storz_bickel.api.devices.base import SBDevice
from custom_components.storz_bickel.api.models import (
    DeviceCapabilities,
    DeviceType,
    SBDeviceState,
)

if TYPE_CHECKING:
    from bleak.backends.characteristic import BleakGATTCharacteristic
    from bleak.backends.device import BLEDevice

_FRAME_LEN = 20
# Re-request the lifetime counters / identity every Nth poll (they change slowly).
_EXTENDED_REFRESH_EVERY = 30


def _build_frame(
    cmd: int, mask: int = 0, byte_values: dict[int, int] | None = None
) -> bytes:
    """Build a 20-byte control frame with an optional per-byte payload map."""
    frame = bytearray(_FRAME_LEN)
    frame[0] = cmd
    frame[1] = mask
    for index, value in (byte_values or {}).items():
        frame[index] = value & 0xFF
    return bytes(frame)


def _build_interface_frame(
    mask: int = 0, byte_values: dict[int, int] | None = None
) -> bytes:
    """Build the shorter interface-settings frame (brightness, vibration)."""
    frame = bytearray(c.VENTY_INTERFACE_FRAME_LEN)
    frame[0] = c.VENTY_CMD_INTERFACE
    frame[1] = mask
    for index, value in (byte_values or {}).items():
        frame[index] = value & 0xFF
    return bytes(frame)


class VentyVeazyDevice(SBDevice):
    """Shared adapter for the Venty and Veazy portable vaporizers."""

    capabilities = DeviceCapabilities(
        vibration=True,
        auto_shutoff=True,
        boost_temperature=True,
        battery=True,
        heater_runtime=True,
        temperature_unit_display=True,
        superboost_temperature=True,
        heater_mode=True,
        charger=True,
        setpoint_reached=True,
        eco_mode=True,
    )
    temp_min = c.PORTABLE_TEMP_MIN
    temp_max = c.PORTABLE_TEMP_MAX

    def __init__(self, ble_device: BLEDevice) -> None:
        """Initialize the portable adapter."""
        super().__init__(ble_device)
        self._poll_count = 0

    async def _read_static_info(self) -> None:
        """Identity arrives asynchronously via the device-data command notification."""
        await self._request(c.VENTY_CMD_DEVICE_DATA)

    async def _subscribe(self) -> None:
        """Subscribe to the single control characteristic for all responses."""
        await self._start_notify(c.VENTY_UUID_CONTROL, self._handle_notification)

    async def _request(self, cmd: int) -> None:
        """Write a bare request frame for the given command."""
        await self._write(c.VENTY_UUID_CONTROL, _build_frame(cmd), response=False)

    def _handle_notification(
        self, _char: BleakGATTCharacteristic, data: bytearray
    ) -> None:
        """Dispatch a notification frame by its echoed command byte."""
        if not data:
            return
        command = data[0]
        if command == c.VENTY_CMD_STATUS:
            self._parse_status(data)
        elif command == c.VENTY_CMD_EXTENDED_DATA:
            self._parse_extended(data)
        elif command == c.VENTY_CMD_DEVICE_DATA:
            self._parse_device_data(data)
        elif command == c.VENTY_CMD_INTERFACE:
            self._parse_interface(data)
        else:
            return
        self._fire_callbacks()

    def _parse_status(self, data: bytearray) -> None:
        """Parse the main status frame (temperatures, battery, heater mode, flags)."""
        if len(data) < c.VENTY_STATUS_MIN_LEN:
            return
        current_raw = int.from_bytes(
            data[c.VENTY_STATUS_CURRENT_TEMP_LO : c.VENTY_STATUS_CURRENT_TEMP_LO + 2],
            byteorder="little",
        )
        # Some firmwares (e.g. Venty V01.11) never report a live reading.
        self._state.current_temperature = (
            None
            if current_raw == c.VENTY_CURRENT_TEMP_UNAVAILABLE
            else round(current_raw / c.TEMP_SCALE, 1)
        )
        target_raw = int.from_bytes(
            data[c.VENTY_STATUS_TARGET_TEMP_LO : c.VENTY_STATUS_TARGET_TEMP_LO + 2],
            byteorder="little",
        )
        self._state.target_temperature = round(target_raw / c.TEMP_SCALE)
        self._state.boost_temperature = data[c.VENTY_STATUS_BOOST_TEMP]
        self._state.superboost_temperature = data[c.VENTY_STATUS_SUPERBOOST_TEMP]
        self._state.battery_level = data[c.VENTY_STATUS_BATTERY]
        auto_off_seconds = int.from_bytes(
            data[c.VENTY_STATUS_AUTO_OFF_LO : c.VENTY_STATUS_AUTO_OFF_LO + 2],
            byteorder="little",
        )
        self._state.auto_shutoff_minutes = auto_off_seconds // 60
        mode = data[c.VENTY_STATUS_HEATER_MODE]
        self._state.heater_on = mode > c.VENTY_HEATER_MODE_OFF
        self._state.heater_mode = (
            c.VENTY_HEATER_MODES[mode] if mode < len(c.VENTY_HEATER_MODES) else None
        )
        self._state.charging = data[c.VENTY_STATUS_CHARGER] > 0
        settings = data[c.VENTY_STATUS_SETTINGS]
        self._state.fahrenheit = bool(settings & c.VENTY_SETTING_UNIT_FAHRENHEIT)
        self._state.setpoint_reached = bool(settings & c.VENTY_SETTING_SETPOINT_REACHED)
        self._state.eco_charge = bool(settings & c.VENTY_SETTING_ECO_CHARGE)
        self._state.eco_voltage = bool(settings & c.VENTY_SETTING_ECO_VOLTAGE)
        self._state.auto_shutoff_enabled = auto_off_seconds > 0

    def _parse_interface(self, data: bytearray) -> None:
        """Parse the interface-settings frame (display brightness, vibration)."""
        if len(data) <= c.VENTY_INTERFACE_VIBRATION:
            return
        brightness = data[c.VENTY_INTERFACE_BRIGHTNESS]
        if c.VENTY_BRIGHTNESS_MIN <= brightness <= c.VENTY_BRIGHTNESS_MAX:
            self._state.display_brightness_level = brightness
        self._state.vibration = bool(data[c.VENTY_INTERFACE_VIBRATION])

    def _parse_extended(self, data: bytearray) -> None:
        """Parse the extended-data frame (lifetime heater runtime + charge time)."""
        if len(data) < c.VENTY_EXT_BATTERY_CHARGE_OFF + 3:
            return
        self._state.heater_runtime_minutes = int.from_bytes(
            data[c.VENTY_EXT_HEATER_RUNTIME_OFF : c.VENTY_EXT_HEATER_RUNTIME_OFF + 3],
            byteorder="little",
        )
        self._state.battery_charge_time_minutes = int.from_bytes(
            data[c.VENTY_EXT_BATTERY_CHARGE_OFF : c.VENTY_EXT_BATTERY_CHARGE_OFF + 3],
            byteorder="little",
        )

    def _parse_device_data(self, data: bytearray) -> None:
        """Parse the device-data frame (serial number = prefix bytes 15-16 + name 9-14)."""
        if len(data) < 17:
            return
        prefix = bytes(data[15:17]).decode("utf-8", errors="replace")
        name = bytes(data[9:15]).decode("utf-8", errors="replace")
        serial = (prefix + name).strip()
        self._state.serial_number = serial or None

    async def async_poll(self) -> SBDeviceState:
        """Request the status frame and, periodically, the lifetime counters."""
        await self._request(c.VENTY_CMD_STATUS)
        await self._write(c.VENTY_UUID_CONTROL, _build_interface_frame(), response=False)
        if self._poll_count % _EXTENDED_REFRESH_EVERY == 0:
            await self._request(c.VENTY_CMD_EXTENDED_DATA)
        self._poll_count += 1
        return self._state

    # --- Commands ---------------------------------------------------------- #

    async def async_set_target_temperature(self, celsius: float) -> None:
        """Write the target temperature (uint16 LE tenths across bytes 4-5)."""
        safe = round(self._clamp(celsius, self.temp_min, self.temp_max))
        raw = safe * c.TEMP_SCALE
        await self._write(
            c.VENTY_UUID_CONTROL,
            _build_frame(
                c.VENTY_CMD_STATUS,
                c.VENTY_WRITE_SET_TEMPERATURE,
                {4: raw & 0xFF, 5: raw >> 8},
            ),
        )
        self._state.target_temperature = safe
        self._fire_callbacks()

    async def async_set_heater(self, *, on: bool) -> None:
        """Set the heater mode (normal when on, off otherwise)."""
        mode = c.VENTY_HEATER_MODE_NORMAL if on else c.VENTY_HEATER_MODE_OFF
        await self._write(
            c.VENTY_UUID_CONTROL,
            _build_frame(
                c.VENTY_CMD_STATUS,
                c.VENTY_WRITE_HEATER,
                {c.VENTY_STATUS_HEATER_MODE: mode},
            ),
        )
        self._state.heater_on = on
        self._fire_callbacks()

    async def async_set_boost_temperature(self, celsius: float) -> None:
        """Write the boost-offset temperature (single byte)."""
        value = int(self._clamp(celsius, 0, 30))
        await self._write(
            c.VENTY_UUID_CONTROL,
            _build_frame(
                c.VENTY_CMD_STATUS,
                c.VENTY_WRITE_SET_BOOST,
                {c.VENTY_STATUS_BOOST_TEMP: value},
            ),
        )
        self._state.boost_temperature = value
        self._fire_callbacks()

    async def async_set_auto_shutoff_minutes(self, minutes: int) -> None:
        """Write the auto-shutoff timer (uint16 LE seconds across bytes 9-10)."""
        seconds = max(0, minutes) * 60
        await self._write(
            c.VENTY_UUID_CONTROL,
            _build_frame(
                c.VENTY_CMD_STATUS,
                c.VENTY_WRITE_AUTO_SHUTOFF,
                {
                    c.VENTY_STATUS_AUTO_OFF_LO: seconds & 0xFF,
                    c.VENTY_STATUS_AUTO_OFF_LO + 1: seconds >> 8,
                },
            ),
        )
        self._state.auto_shutoff_minutes = minutes
        self._fire_callbacks()

    async def async_set_vibration(self, *, on: bool) -> None:
        """Toggle vibration feedback via the interface-settings command."""
        await self._write(
            c.VENTY_UUID_CONTROL,
            _build_interface_frame(
                c.VENTY_INTERFACE_WRITE_VIBRATION,
                {c.VENTY_INTERFACE_VIBRATION: 1 if on else 0},
            ),
        )
        self._state.vibration = on
        self._fire_callbacks()

    async def async_set_display_brightness_level(self, level: int) -> None:
        """Set the display brightness level (1-9) via the interface command."""
        value = int(self._clamp(level, c.VENTY_BRIGHTNESS_MIN, c.VENTY_BRIGHTNESS_MAX))
        await self._write(
            c.VENTY_UUID_CONTROL,
            _build_interface_frame(
                c.VENTY_INTERFACE_WRITE_BRIGHTNESS,
                {c.VENTY_INTERFACE_BRIGHTNESS: value},
            ),
        )
        self._state.display_brightness_level = value
        self._fire_callbacks()

    async def async_set_superboost_temperature(self, celsius: float) -> None:
        """Write the superboost offset (single byte, added on top of boost)."""
        value = int(self._clamp(celsius, 0, 30))
        await self._write(
            c.VENTY_UUID_CONTROL,
            _build_frame(
                c.VENTY_CMD_STATUS,
                c.VENTY_WRITE_SET_SUPERBOOST,
                {c.VENTY_STATUS_SUPERBOOST_TEMP: value},
            ),
        )
        self._state.superboost_temperature = value
        self._fire_callbacks()

    async def async_set_heater_mode(self, mode: str) -> None:
        """Set the heater mode: off, normal, boost or superboost."""
        value = c.VENTY_HEATER_MODES.index(mode)
        await self._write(
            c.VENTY_UUID_CONTROL,
            _build_frame(
                c.VENTY_CMD_STATUS,
                c.VENTY_WRITE_HEATER,
                {c.VENTY_STATUS_HEATER_MODE: value},
            ),
        )
        self._state.heater_mode = mode
        self._state.heater_on = value > c.VENTY_HEATER_MODE_OFF
        self._fire_callbacks()

    async def _write_setting_bit(self, bit: int, *, on: bool) -> None:
        """Change one settings-byte flag; byte 15 masks which bits the write touches."""
        await self._write(
            c.VENTY_UUID_CONTROL,
            _build_frame(
                c.VENTY_CMD_STATUS,
                c.VENTY_WRITE_SETTINGS,
                {
                    c.VENTY_STATUS_SETTINGS: bit if on else 0,
                    c.VENTY_STATUS_SETTINGS_MASK: bit,
                },
            ),
        )

    async def async_set_eco_charge(self, *, on: bool) -> None:
        """Toggle the battery-friendly eco charging mode."""
        await self._write_setting_bit(c.VENTY_SETTING_ECO_CHARGE, on=on)
        self._state.eco_charge = on
        self._fire_callbacks()

    async def async_set_eco_voltage(self, *, on: bool) -> None:
        """Toggle the eco voltage mode (reduced charge-end voltage)."""
        await self._write_setting_bit(c.VENTY_SETTING_ECO_VOLTAGE, on=on)
        self._state.eco_voltage = on
        self._fire_callbacks()

    async def async_set_fahrenheit(self, *, on: bool) -> None:
        """Toggle the Fahrenheit-display settings bit."""
        await self._write_setting_bit(c.VENTY_SETTING_UNIT_FAHRENHEIT, on=on)
        self._state.fahrenheit = on
        self._fire_callbacks()


class VentyDevice(VentyVeazyDevice):
    """Adapter for the Storz & Bickel Venty."""

    device_type = DeviceType.VENTY
    # Only the Venty has the 9-level display brightness setting.
    capabilities = replace(VentyVeazyDevice.capabilities, display_brightness_level=True)


class VeazyDevice(VentyVeazyDevice):
    """Adapter for the Storz & Bickel Veazy."""

    device_type = DeviceType.VEAZY
