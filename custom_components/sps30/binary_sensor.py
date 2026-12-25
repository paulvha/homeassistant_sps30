"""Binary sensor platform for Sensirion SPS30 status flags."""
from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SPS30Coordinator


@dataclass(frozen=True, kw_only=True)
class SPS30BinarySensorEntityDescription(BinarySensorEntityDescription):
    """Describes an SPS30 status flag binary sensor."""

    data_key: str


BINARY_SENSORS: tuple[SPS30BinarySensorEntityDescription, ...] = (
    SPS30BinarySensorEntityDescription(
        key="speed_warning",
        translation_key="speed_warning",
        data_key="speed_warning",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SPS30BinarySensorEntityDescription(
        key="laser_error",
        translation_key="laser_error",
        data_key="laser_error",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SPS30BinarySensorEntityDescription(
        key="fan_error",
        translation_key="fan_error",
        data_key="fan_error",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SPS30BinarySensorEntityDescription(
        key="started",
        translation_key="started",
        data_key="started",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up SPS30 binary sensors from a config entry."""
    coordinator: SPS30Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        SPS30BinarySensor(coordinator, entry, description)
        for description in BINARY_SENSORS
    )


class SPS30BinarySensor(CoordinatorEntity[SPS30Coordinator], BinarySensorEntity):
    """Binary sensor representing one SPS30 status register flag."""

    entity_description: SPS30BinarySensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: SPS30Coordinator,
        entry: ConfigEntry,
        description: SPS30BinarySensorEntityDescription,
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        unique_base = entry.unique_id or entry.entry_id
        self._attr_unique_id = f"{unique_base}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Sensirion",
            model="SPS30",
            serial_number=coordinator.serial_number,
            sw_version=coordinator.firmware_version,
        )

    @property
    def is_on(self) -> bool | None:
        """Return True when the status flag bit is set."""
        if not self.coordinator.data:
            return None
        return self.coordinator.data.get(self.entity_description.data_key)
