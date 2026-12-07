"""Button to refresh Solis Cloud data on demand."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .entity import iter_inverters


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        SolisRefreshButton(coordinator, sn, station)
        for _, sn, station, _ in iter_inverters(coordinator)
    )


class SolisRefreshButton(CoordinatorEntity, ButtonEntity):
    """Fetch fresh data (sensors and settings) from Solis Cloud."""

    def __init__(self, coordinator, inverter_sn: str, station_name: str) -> None:
        super().__init__(coordinator)
        self._inverter_sn = inverter_sn
        self._attr_name = f"{station_name} Refresh Data"
        self._attr_unique_id = f"{inverter_sn}_refresh"

    @property
    def device_info(self):
        return {"identifiers": {(DOMAIN, self._inverter_sn)}}

    async def async_press(self) -> None:
        await self.coordinator.async_request_refresh()
