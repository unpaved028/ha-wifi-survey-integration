"""Button: start a measurement run."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import WifiSurveyConfigEntry
from .entity import WifiSurveyEntity


async def async_setup_entry(hass: HomeAssistant, entry: WifiSurveyConfigEntry,
                            async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([StartMeasurementButton(entry.runtime_data)])


class StartMeasurementButton(WifiSurveyEntity, ButtonEntity):
    _attr_translation_key = "start_measurement"
    _attr_icon = "mdi:radar"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "start_measurement")

    async def async_press(self) -> None:
        await self.coordinator.async_start_measurement(scan=True)
