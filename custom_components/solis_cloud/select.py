"""Select entity for the Solis Cloud storage mode."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CID_STORAGE_MODE,
    DOMAIN,
    STORAGE_BIT_FEED_IN_PRIORITY,
    STORAGE_BIT_SELF_USE,
)
from .entity import SolisControlEntity, iter_inverters

MODES = {
    "Self Use": STORAGE_BIT_SELF_USE,
    "Feed In Priority": STORAGE_BIT_FEED_IN_PRIORITY,
}
MODE_MASK = STORAGE_BIT_SELF_USE | STORAGE_BIT_FEED_IN_PRIORITY


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    store = hass.data[DOMAIN][entry.entry_id]
    coordinator, api = store["coordinator"], store["api"]
    async_add_entities(
        SolisStorageModeSelect(coordinator, api, inv_id, sn, station, "storage_mode", "Storage Mode")
        for inv_id, sn, station, control in iter_inverters(coordinator)
        if CID_STORAGE_MODE in control
    )


class SolisStorageModeSelect(SolisControlEntity, SelectEntity):
    """Main operating mode; other flags (reserve, grid charge, TOU) are kept."""

    _required_cid = CID_STORAGE_MODE
    _attr_options = list(MODES)

    @property
    def current_option(self) -> str | None:
        value = self._cid_value(CID_STORAGE_MODE)
        if value is None:
            return None
        for option, bit in MODES.items():
            if value & bit:
                return option
        return None

    @property
    def extra_state_attributes(self):
        return {"raw_value": self._cid_value(CID_STORAGE_MODE)}

    async def async_select_option(self, option: str) -> None:
        bit = MODES[option]
        new = await self._async_call(
            self._api.update_storage_mode_bits, self._inverter_sn, bit, MODE_MASK & ~bit
        )
        self._store(CID_STORAGE_MODE, new)
