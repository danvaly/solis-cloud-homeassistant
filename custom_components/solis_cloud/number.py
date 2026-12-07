"""Number entities for Solis Cloud battery SOC settings."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CID_BACKUP_SOC, CID_FORCE_CHARGE_SOC, CID_OVERDISCHARGE_SOC, DOMAIN
from .entity import SolisControlEntity, iter_inverters

# (cid, key, name, min, max)
NUMBER_DEFINITIONS = [
    (CID_BACKUP_SOC, "backup_soc", "Battery Reserve SOC", 0, 100),
    (CID_OVERDISCHARGE_SOC, "overdischarge_soc", "Overdischarge SOC", 5, 100),
    (CID_FORCE_CHARGE_SOC, "force_charge_soc", "Force Charge SOC", 0, 100),
]


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    store = hass.data[DOMAIN][entry.entry_id]
    coordinator, api = store["coordinator"], store["api"]
    entities = [
        SolisSocNumber(coordinator, api, inv_id, sn, station, *definition)
        for inv_id, sn, station, control in iter_inverters(coordinator)
        for definition in NUMBER_DEFINITIONS
        if definition[0] in control
    ]
    async_add_entities(entities)


class SolisSocNumber(SolisControlEntity, NumberEntity):
    """A battery SOC limit stored on the inverter."""

    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator, api, inverter_id, inverter_sn, station_name,
                 cid, key, name, min_value, max_value) -> None:
        super().__init__(coordinator, api, inverter_id, inverter_sn, station_name, key, name)
        self._required_cid = cid
        self._attr_native_min_value = min_value
        self._attr_native_max_value = max_value

    @property
    def native_value(self) -> int | None:
        return self._cid_value(self._required_cid)

    async def async_set_native_value(self, value: float) -> None:
        value = int(round(value))
        await self._async_call(self._api.write_setting, self._inverter_sn, self._required_cid, value)
        self._store(self._required_cid, value)
