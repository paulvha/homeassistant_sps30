"""DataUpdateCoordinator for the SPS30 integration."""
from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_ADDR,
    CONF_BUS,
    CONF_SCAN_INTERVAL,
    DEFAULT_ADDR,
    DEFAULT_BUS,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)

from .sps30 import SPS30

_LOGGER = logging.getLogger(__name__)

class SPS30Coordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinate polling of the SPS30 sensor via the executor."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        scan_interval = int(
            entry.options.get(
                CONF_SCAN_INTERVAL,
                entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
            )
        )
        _LOGGER.debug("Coordinator starting with scan_interval: %s (options=%s, data=%s)", scan_interval, entry.options, entry.data)
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
            config_entry=entry,
        )
        self.bus: int = int(entry.data.get(CONF_BUS, DEFAULT_BUS))
        addr: int = int(entry.data.get(CONF_ADDR, DEFAULT_ADDR))
        self.reader = SPS30(i2c_bus=self.bus, addr=addr)
        self.serial_number: str | None = None
        self.firmware_version: str | None = None

    def open_bus(self) -> None:
        """Open the I2C bus and start continuous measurement (blocking)."""
        self.reader.open()
        self.serial_number = self.reader.read_serial_number()
        self.firmware_version = self.reader.read_firmware()

    def close_bus(self) -> None:
        """Stop measurement and close the I2C bus (blocking)."""
        self.reader.close()

    def stop_sensor(self) -> None:
        """Stop measurement NOT close I2C bus."""
        self.reader.stop_measurement()
                
    def start_fan_cleaning(self) -> None:
        """Trigger manual fan cleaning on the SPS30 (blocking)."""
        self.reader.start_fan_cleaning()
    
    def clear_status_register(self) -> None:
        """Clear the SPS30 Device Status Register (blocking)."""
        self.reader.clear_status_register()

    def reset_device(self) -> None:
        """Reset the SPS30 and restart measurement (blocking)."""
        self.reader.reset()

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch latest data from the SPS30 without blocking the event loop."""
        try:
            return await self.hass.async_add_executor_job(self.reader.read)
        except OSError as err:
            raise UpdateFailed(f"Error communicating with SPS30: {err}") from err
