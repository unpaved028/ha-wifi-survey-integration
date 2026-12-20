"""Sensors: coverage per floor and band, last measurement, findings, setup progress."""
from __future__ import annotations

from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import WifiSurveyConfigEntry
from .api import FloorCoverage
from .entity import WifiSurveyEntity


async def async_setup_entry(hass: HomeAssistant, entry: WifiSurveyConfigEntry,
                            async_add_entities: AddEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def add_floor_sensors() -> None:
        new = []
        for fc in coordinator.data.floors:
            key = f"coverage_{fc.floor_id}_{fc.band}"
            if key not in known:
                known.add(key)
                new.append(CoverageSensor(coordinator, fc))
        if new:
            async_add_entities(new)

    async_add_entities([LastMeasurementSensor(coordinator), FindingsSensor(coordinator),
                        SetupSensor(coordinator)])
    add_floor_sensors()
    entry.async_on_unload(coordinator.async_add_listener(add_floor_sensors))


class CoverageSensor(WifiSurveyEntity, SensorEntity):
    """Share of the floor area with good signal."""
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "coverage"
    _attr_icon = "mdi:wifi"

    def __init__(self, coordinator, fc: FloorCoverage) -> None:
        super().__init__(coordinator, f"coverage_{fc.floor_id}_{fc.band}")
        self._floor_id, self._band = fc.floor_id, fc.band
        self._attr_translation_placeholders = {"floor": fc.name, "band": fc.band}

    def _fc(self) -> FloorCoverage | None:
        return next((f for f in self.coordinator.data.floors
                     if f.floor_id == self._floor_id and f.band == self._band), None)

    @property
    def available(self) -> bool:
        fc = self._fc()
        return super().available and fc is not None and fc.good is not None

    @property
    def native_value(self) -> int | None:
        fc = self._fc()
        return fc.good if fc else None

    @property
    def extra_state_attributes(self) -> dict:
        fc = self._fc()
        if not fc:
            return {}
        return {"sufficient": fc.sufficient, "weak": fc.weak, "area_m2": fc.area_m2,
                "floor_level": fc.level}


class LastMeasurementSensor(WifiSurveyEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_translation_key = "last_measurement"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "last_measurement")

    @property
    def native_value(self) -> datetime | None:
        ts = self.coordinator.data.measured_at
        return datetime.fromisoformat(ts) if ts else None


class FindingsSensor(WifiSurveyEntity, SensorEntity):
    """Number of recommendations rated warning or error."""
    _attr_translation_key = "findings"
    _attr_icon = "mdi:lightbulb-on-outline"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "findings")

    @property
    def native_value(self) -> int:
        return self.coordinator.data.findings_warn

    @property
    def extra_state_attributes(self) -> dict:
        return {"total": self.coordinator.data.findings_total}


class SetupSensor(WifiSurveyEntity, SensorEntity):
    """Open setup steps in the app (floor plans, access points, measurements)."""
    _attr_translation_key = "setup_todo"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:format-list-checks"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "setup_todo")

    @property
    def native_value(self) -> int | None:
        return self.coordinator.data.steps_todo

    @property
    def extra_state_attributes(self) -> dict:
        return {"done": self.coordinator.data.steps_done, "app_version": self.coordinator.data.version}
