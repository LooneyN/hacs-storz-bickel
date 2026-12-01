"""Select platform for Storz & Bickel modes (Venty/Veazy heater mode)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from homeassistant.components.select import SelectEntity, SelectEntityDescription

from custom_components.storz_bickel.api.const import VENTY_HEATER_MODES
from custom_components.storz_bickel.const import PARALLEL_UPDATES as _PARALLEL_UPDATES
from custom_components.storz_bickel.entity import StorzBickelEntity

if TYPE_CHECKING:
    from collections.abc import Callable, Coroutine

    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from custom_components.storz_bickel.api import SBDevice, SBDeviceState
    from custom_components.storz_bickel.data import StorzBickelConfigEntry

PARALLEL_UPDATES = _PARALLEL_UPDATES


@dataclass(frozen=True, kw_only=True)
class StorzBickelSelectEntityDescription(SelectEntityDescription):
    """Describes a Storz & Bickel select entity."""

    capability: str
    value_fn: Callable[[SBDeviceState], str | None]
    select_fn: Callable[[SBDevice, str], Coroutine[Any, Any, None]]


SELECTS: tuple[StorzBickelSelectEntityDescription, ...] = (
    StorzBickelSelectEntityDescription(
        key="heater_mode",
        translation_key="heater_mode",
        capability="heater_mode",
        icon="mdi:fire-circle",
        options=list(VENTY_HEATER_MODES),
        value_fn=lambda state: state.heater_mode,
        select_fn=lambda device, option: device.async_set_heater_mode(option),
    ),
)


async def async_setup_entry(
    _hass: HomeAssistant,
    entry: StorzBickelConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up select entities supported by the connected device."""
    coordinator = entry.runtime_data.coordinator
    capabilities = coordinator.device.capabilities
    async_add_entities(
        StorzBickelSelect(coordinator, description)
        for description in SELECTS
        if getattr(capabilities, description.capability)
    )


class StorzBickelSelect(StorzBickelEntity, SelectEntity):
    """A capability-gated mode selector."""

    entity_description: StorzBickelSelectEntityDescription

    @property
    def current_option(self) -> str | None:
        """Return the currently active option."""
        return self.entity_description.value_fn(self.data)

    async def async_select_option(self, option: str) -> None:
        """Write the selected option to the device."""
        await self.entity_description.select_fn(self.device, option)
