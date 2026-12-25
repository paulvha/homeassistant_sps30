"""Button platform for Sensirion SPS30."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.button import (
    ButtonDeviceClass,
    ButtonEntity,
    ButtonEntityDescription,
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
class SPS30ButtonEntityDescription(ButtonEntityDescription):
    """Describes an SPS30 action button."""

    press_fn: Callable[[SPS30Coordinator], None]


BUTTONS: tuple[SPS30ButtonEntityDescription, ...] = (
    SPS30ButtonEntityDescription(
        key="start_fan_cleaning",
        translation_key="start_fan_cleaning",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:fan",
        press_fn=lambda c: c.start_fan_cleaning(),
    ),
    SPS30ButtonEntityDescription(
        key="clear_status_register",
        translation_key="clear_status_register",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:eraser",
        press_fn=lambda c: c.clear_status_register(),
    ),
    SPS30ButtonEntityDescription(
        key="reset",
        translation_key="reset",
        device_class=ButtonDeviceClass.RESTART,
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: c.reset_device(),
    ),
    SPS30ButtonEntityDescription(
        key="stop_sensor",
        translation_key="stop_sensor",
        icon="mdi:stop",
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: c.stop_sensor(),         # not closing bus
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up SPS30 button entities from a config entry."""
    coordinator: SPS30Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        SPS30Button(coordinator, entry, description)
        for description in BUTTONS
    )


class SPS30Button(CoordinatorEntity[SPS30Coordinator], ButtonEntity):
    """Action button for the Sensirion SPS30."""

    entity_description: SPS30ButtonEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: SPS30Coordinator,
        entry: ConfigEntry,
        description: SPS30ButtonEntityDescription,
    ) -> None:
        """Initialize the button."""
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

    async def async_press(self) -> None:
        """Execute the button action and refresh coordinator data."""
        await self.hass.async_add_executor_job(
            self.entity_description.press_fn,
            self.coordinator,
        )
        await self.coordinator.async_request_refresh()
