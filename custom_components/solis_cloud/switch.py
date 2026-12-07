"""Switch entities for Solis Cloud storage mode flags."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CID_STORAGE_MODE,
    DOMAIN,
    STORAGE_BIT_BATTERY_RESERVE,
    STORAGE_BIT_GRID_CHARGE,
    STORAGE_BIT_TOU,
)
from .entity import SolisControlEntity, iter_inverters

# (bit, key, name)
SWITCH_DEFINITIONS = [
    (STORAGE_BIT_GRID_CHARGE, "allow_grid_charge", "Allow Grid Charge"),
    (STORAGE_BIT_BATTERY_RESERVE, "battery_reserve", "Battery Reserve"),
    (STORAGE_BIT_TOU, "time_of_use", "Time Of Use"),
]


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    store = hass.data[DOMAIN][entry.entry_id]
    coordinator, api = store["coordinator"], store["api"]
    entities = [
        SolisStorageBitSwitch(coordinator, api, inv_id, sn, station, *definition)
        for inv_id, sn, station, control in iter_inverters(coordinator)
        if CID_STORAGE_MODE in control
        for definition in SWITCH_DEFINITIONS
    ]
    async_add_entities(entities)


class SolisStorageBitSwitch(SolisControlEntity, SwitchEntity):
    """One flag of the inverter storage mode register."""

    _required_cid = CID_STORAGE_MODE

    def __init__(self, coordinator, api, inverter_id, inverter_sn, station_name,
                 bit, key, name) -> None:
        super().__init__(coordinator, api, inverter_id, inverter_sn, station_name, key, name)
        self._bit = bit

    @property
    def is_on(self) -> bool | None:
        value = self._cid_value(CID_STORAGE_MODE)
        return None if value is None else bool(value & self._bit)

    async def _set(self, on: bool) -> None:
        new = await self._async_call(
            self._api.update_storage_mode_bits,
            self._inverter_sn,
            self._bit if on else 0,
            0 if on else self._bit,
        )
        self._store(CID_STORAGE_MODE, new)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(False)
