"""Switch platform for Storz & Bickel on/off controls (pump, vibration, auto-shutoff)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory

from custom_components.storz_bickel.const import PARALLEL_UPDATES as _PARALLEL_UPDATES
from custom_components.storz_bickel.entity import StorzBickelEntity

if TYPE_CHECKING:
    from collections.abc import Callable, Coroutine

    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from custom_components.storz_bickel.api import SBDevice, SBDeviceState
    from custom_components.storz_bickel.coordinator import (
        StorzBickelDataUpdateCoordinator,
    )
    from custom_components.storz_bickel.data import StorzBickelConfigEntry

PARALLEL_UPDATES = _PARALLEL_UPDATES


@dataclass(frozen=True, kw_only=True)
class StorzBickelSwitchEntityDescription(SwitchEntityDescription):
    """Describes a Storz & Bickel switch entity."""

    capability: str
    is_on_fn: Callable[[SBDeviceState], bool | None]
    set_fn: Callable[[SBDevice, bool], Coroutine[Any, Any, None]]
    # Invoked before turning on; raises to reject the request (e.g. cooldown).
    turn_on_guard: Callable[[StorzBickelDataUpdateCoordinator], None] | None = None


def _pump_turn_on_guard(coordinator: StorzBickelDataUpdateCoordinator) -> None:
    """Reject pump turn-on requests while the post-off cooldown is running."""
    if coordinator.pump_guard is not None:
        coordinator.pump_guard.raise_if_cooldown_active()


SWITCHES: tuple[StorzBickelSwitchEntityDescription, ...] = (
    StorzBickelSwitchEntityDescription(
        key="heater",
        translation_key="heater",
        capability="heater",
        icon="mdi:fire",
        is_on_fn=lambda state: state.heater_on,
        set_fn=lambda device, on: device.async_set_heater(on=on),
    ),
    StorzBickelSwitchEntityDescription(
        key="pump",
        translation_key="pump",
        capability="pump",
        icon="mdi:fan",
        is_on_fn=lambda state: state.pump_on,
        set_fn=lambda device, on: device.async_set_pump(on=on),
        turn_on_guard=_pump_turn_on_guard,
    ),
    StorzBickelSwitchEntityDescription(
        key="vibration",
        translation_key="vibration",
        capability="vibration",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:vibrate",
        is_on_fn=lambda state: state.vibration,
        set_fn=lambda device, on: device.async_set_vibration(on=on),
    ),
    StorzBickelSwitchEntityDescription(
        key="auto_shutoff_enabled",
        translation_key="auto_shutoff_enabled",
        capability="auto_shutoff_toggle",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:timer-off-outline",
        is_on_fn=lambda state: state.auto_shutoff_enabled,
        set_fn=lambda device, on: device.async_set_auto_shutoff(on=on),
    ),
    StorzBickelSwitchEntityDescription(
        key="fahrenheit_display",
        translation_key="fahrenheit_display",
        capability="temperature_unit_display",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:thermometer",
        is_on_fn=lambda state: state.fahrenheit,
        set_fn=lambda device, on: device.async_set_fahrenheit(on=on),
    ),
    StorzBickelSwitchEntityDescription(
        key="eco_charge",
        translation_key="eco_charge",
        capability="eco_mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:battery-heart-variant",
        is_on_fn=lambda state: state.eco_charge,
        set_fn=lambda device, on: device.async_set_eco_charge(on=on),
    ),
    StorzBickelSwitchEntityDescription(
        key="eco_voltage",
        translation_key="eco_voltage",
        capability="eco_mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:battery-arrow-down-outline",
        is_on_fn=lambda state: state.eco_voltage,
        set_fn=lambda device, on: device.async_set_eco_voltage(on=on),
    ),
)


async def async_setup_entry(
    _hass: HomeAssistant,
    entry: StorzBickelConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up switch entities supported by the connected device."""
    coordinator = entry.runtime_data.coordinator
    capabilities = coordinator.device.capabilities
    async_add_entities(
        StorzBickelSwitch(coordinator, description)
        for description in SWITCHES
        if getattr(capabilities, description.capability)
    )


class StorzBickelSwitch(StorzBickelEntity, SwitchEntity):
    """A capability-gated on/off control."""

    entity_description: StorzBickelSwitchEntityDescription

    @property
    def is_on(self) -> bool | None:
        """Return whether the control is currently on."""
        return self.entity_description.is_on_fn(self.data)

    async def async_turn_on(self, **_kwargs: Any) -> None:
        """Turn the control on.

        Raises:
            ServiceValidationError: If the description's ``turn_on_guard``
                rejects the request (e.g. the pump cooldown is active).
        """
        if (guard := self.entity_description.turn_on_guard) is not None:
            guard(self.coordinator)
        await self.entity_description.set_fn(self.device, True)

    async def async_turn_off(self, **_kwargs: Any) -> None:
        """Turn the control off."""
        await self.entity_description.set_fn(self.device, False)
