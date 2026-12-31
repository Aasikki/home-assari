"""Sensor platform for Neve Assari."""
from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfEnergy
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import CONF_METERING_POINT, DOMAIN, SIGNAL_UPDATED


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the consumption sensors."""
    async_add_entities(
        [
            NeveAssariEnergySensor(hass, entry, daily=False),
            NeveAssariEnergySensor(hass, entry, daily=True),
        ]
    )


class NeveAssariEnergySensor(SensorEntity):
    """Electricity consumption, either the running total or today's usage."""

    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, daily: bool) -> None:
        """Initialize the sensor."""
        mp = entry.data[CONF_METERING_POINT]
        self._entry_id = entry.entry_id
        self._state: dict[str, Any] = hass.data[DOMAIN][entry.entry_id]["state"]
        self._daily = daily
        if daily:
            self._attr_translation_key = "today_consumption"
            self._attr_unique_id = f"{mp}_today_kwh"
            self._attr_state_class = SensorStateClass.TOTAL_INCREASING
        else:
            self._attr_translation_key = "total_consumption"
            self._attr_unique_id = f"{mp}_total_kwh"
            self._attr_state_class = SensorStateClass.TOTAL_INCREASING
        self._attr_device_info = {
            "identifiers": {(DOMAIN, mp)},
            "name": f"Neve Assari ({mp})",
            "manufacturer": "Napapiirin Energia ja Vesi Oy",
            "model": "Assari",
        }

    async def async_added_to_hass(self) -> None:
        """Refresh the state whenever new usage data has been imported."""
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_UPDATED, self._handle_update)
        )

    @callback
    def _handle_update(self, entry_id: str) -> None:
        if entry_id == self._entry_id:
            self.async_write_ha_state()

    @property
    def native_value(self) -> float:
        """Return the running total, or the consumption completed so far today."""
        if not self._daily:
            return round(self._state["sum"], 3)
        daily = self._state.get("daily")
        today = dt_util.now().date().isoformat()
        if daily and daily["date"] == today:
            return round(daily["kwh"], 3)
        return 0.0
