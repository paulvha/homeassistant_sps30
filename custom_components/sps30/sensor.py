"""Sensor platform for Sensirion SPS30."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfDensity, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SPS30Coordinator


@dataclass(frozen=True, kw_only=True)
class SPS30SensorEntityDescription(SensorEntityDescription):
    """Describes a Sensirion SPS30 sensor."""

    value_fn: Callable[[dict[str, Any]], float | str | None]


SENSORS: tuple[SPS30SensorEntityDescription, ...] = (
    SPS30SensorEntityDescription(
        key="v_MassPM1",
        translation_key="mass_pm1",
        native_unit_of_measurement=UnitOfDensity.MICROGRAMS_PER_CUBIC_METER,
        device_class=SensorDeviceClass.PM1,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
        value_fn=lambda d: d.get("v_MassPM1"),
    ),
    SPS30SensorEntityDescription(
        key="v_MassPM2",
        translation_key="mass_pm2",
        native_unit_of_measurement=UnitOfDensity.MICROGRAMS_PER_CUBIC_METER,
        device_class=SensorDeviceClass.PM25,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
        value_fn=lambda d: d.get("v_MassPM2"),
    ),
    SPS30SensorEntityDescription(
        key="v_MassPM4",
        translation_key="mass_pm4",
        native_unit_of_measurement=UnitOfDensity.MICROGRAMS_PER_CUBIC_METER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
        icon="mdi:molecule",
        value_fn=lambda d: d.get("v_MassPM4"),
    ),
    SPS30SensorEntityDescription(
        key="v_MassPM10",
        translation_key="mass_pm10",
        native_unit_of_measurement=UnitOfDensity.MICROGRAMS_PER_CUBIC_METER,
        device_class=SensorDeviceClass.PM10,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
        value_fn=lambda d: d.get("v_MassPM10"),
    ),
    SPS30SensorEntityDescription(
        key="v_NumPM0",
        translation_key="num_pm0",
        native_unit_of_measurement="1/cm³",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:balloon",
        suggested_display_precision=3,
        value_fn=lambda d: d.get("v_NumPM0"),
    ),
    SPS30SensorEntityDescription(
        key="v_NumPM1",
        translation_key="num_pm1",
        native_unit_of_measurement="1/cm³",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:balloon",
        suggested_display_precision=3,
        value_fn=lambda d: d.get("v_NumPM1"),
    ),
    SPS30SensorEntityDescription(
        key="v_NumPM2",
        translation_key="num_pm2",
        native_unit_of_measurement="1/cm³",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:balloon",
        suggested_display_precision=3,
        value_fn=lambda d: d.get("v_NumPM2"),
    ),
    SPS30SensorEntityDescription(
        key="v_NumPM4",
        translation_key="num_pm4",
        native_unit_of_measurement="1/cm³",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:balloon",
        suggested_display_precision=3,
        value_fn=lambda d: d.get("v_NumPM4"),
    ),
    SPS30SensorEntityDescription(
        key="v_NumPM10",
        translation_key="num_pm10",
        native_unit_of_measurement="1/cm³",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:balloon",
        suggested_display_precision=3,
        value_fn=lambda d: d.get("v_NumPM10"),
    ),
    SPS30SensorEntityDescription(
        key="v_TypParticleSize",
        translation_key="typ_particle_size",
        native_unit_of_measurement="nm",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:balloon",
        suggested_display_precision=3,
        value_fn=lambda d: d.get("v_TypParticleSize"),
    ),
    SPS30SensorEntityDescription(
        key="v_StatusRegister",
        translation_key="status_register",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:list-status",
        value_fn=lambda d: d.get("v_StatusRegister"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
    ) -> None:
    """Set up sensors from a config entry."""
    coordinator: SPS30Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        SPS30Sensor(coordinator, entry, description)
        for description in SENSORS
    )


class SPS30Sensor(CoordinatorEntity[SPS30Coordinator], SensorEntity):
    """A sensor for the Sensirion SPS30."""

    entity_description: SPS30SensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: SPS30Coordinator,
        entry: ConfigEntry,
        description: SPS30SensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        unique_base = entry.unique_id or entry.entry_id
        self._attr_unique_id = f"{unique_base}_{description.key}"
        self._attr_suggested_object_id = description.key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Sensirion",
            model="SPS30",
            serial_number=coordinator.serial_number,
            sw_version=coordinator.firmware_version,
        )

    @property
    def native_value(self) -> float | str | None:
        """Return the sensor value."""
        if not self.coordinator.data:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
