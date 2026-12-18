"""The Sensirion SPS30 integration."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import (
    CONF_ADDR,
    CONF_BUS,
    CONF_SCAN_INTERVAL,
    DEFAULT_ADDR,
    DEFAULT_BUS,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)

from .coordinator import SPS30Coordinator

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BUTTON, Platform.BINARY_SENSOR]

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up SPS30 from a config entry."""
    coordinator = SPS30Coordinator(hass, entry)
    try:
        await hass.async_add_executor_job(coordinator.open_bus)
    except OSError as err:
        raise ConfigEntryNotReady(
            f"Cannot open I2C bus {coordinator.bus}: {err}"
        ) from err

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    try:
        await coordinator.async_config_entry_first_refresh()
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    
    except Exception:  # noqa: BLE001 - close the bus, then re-raise
        # Includes ConfigEntryNotReady from the first refresh. Drop the
        # coordinator and close the bus so a retry does not leak the fd.
        hass.data[DOMAIN].pop(entry.entry_id, None)
        await hass.async_add_executor_job(coordinator.close_bus)
        raise
        entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry and close the I2C bus."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        coordinator: SPS30Coordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await hass.async_add_executor_job(coordinator.close_bus)

    return unload_ok

async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload integration when options change."""
    await hass.config_entries.async_reload(entry.entry_id)
