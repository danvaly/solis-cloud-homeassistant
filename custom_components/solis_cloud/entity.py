"""Shared base for Solis Cloud control entities."""
from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator

from .api import SolisCloudAPI
from .const import DOMAIN


def iter_inverters(coordinator: DataUpdateCoordinator):
    """Yield (inverter_id, inverter_sn, station_name, control_values)."""
    data = coordinator.data or {}
    for inv in data.get("records", []):
        sn = inv.get("inverterSn")
        if sn:
            yield inv.get("id"), sn, inv.get("stationName", "Solis"), inv.get("_control", {})


class SolisControlEntity(CoordinatorEntity):
    """Base class for entities that read and write inverter settings."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: DataUpdateCoordinator,
        api: SolisCloudAPI,
        inverter_id: str,
        inverter_sn: str,
        station_name: str,
        key: str,
        name: str,
    ) -> None:
        super().__init__(coordinator)
        self._api = api
        self._inverter_id = inverter_id
        self._inverter_sn = inverter_sn
        self._attr_name = f"{station_name} {name}"
        self._attr_unique_id = f"{inverter_sn}_control_{key}"

    @property
    def device_info(self):
        return {
            "identifiers": {(DOMAIN, self._inverter_sn)},
            "name": f"Solis Inverter {self._inverter_sn}",
            "manufacturer": "Solis",
            "model": "Solar Inverter",
        }

    def _control(self) -> dict[int, int]:
        for inv in (self.coordinator.data or {}).get("records", []):
            if inv.get("inverterSn") == self._inverter_sn:
                return inv.setdefault("_control", {})
        return {}

    def _cid_value(self, cid: int) -> int | None:
        return self._control().get(cid)

    @property
    def available(self) -> bool:
        return super().available and self._required_cid in self._control()

    async def _async_call(self, func, *args: Any) -> Any:
        hass: HomeAssistant = self.hass
        try:
            return await hass.async_add_executor_job(func, *args)
        except Exception as err:
            raise HomeAssistantError(f"Solis Cloud control failed: {err}") from err

    def _store(self, cid: int, value: int) -> None:
        """Keep the written value until the next poll confirms it."""
        self._control()[cid] = value
        self.coordinator.async_update_listeners()
