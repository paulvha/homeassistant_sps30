"""Config flow for Sensirion SPS30."""
from __future__ import annotations

from typing import Any
import logging
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector
from homeassistant.config_entries import OptionsFlowWithReload

from .const import (
    CONF_ADDR,
    CONF_BUS,
    CONF_SCAN_INTERVAL,
    DEFAULT_ADDR,
    DEFAULT_BUS,
    DEFAULT_NAME,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)
from .sps30 import parse_i2c_address, probe_device

_LOGGER = logging.getLogger(__name__)

def _box_number(
    *,
    min_value: float | None = None,
    max_value: float | None = None,
    step: float = 1,
) -> selector.NumberSelector:
    """Number field rendered as a text box (not a slider)."""
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=min_value,
            max=max_value,
            step=step,
            mode=selector.NumberSelectorMode.BOX,
        )
    )

async def _async_validate_i2c(hass: HomeAssistant, bus: int, addr: int) -> str | None:
    """Try a quick I2C read; return error key or None on success."""

    def _probe() -> bool:
        return bool(probe_device(bus, addr))

    try:
        ok = await hass.async_add_executor_job(_probe)
    except OSError:
        return "cannot_connect"
    except Exception:  # noqa: BLE001
        return "unknown"
    return None if ok else "cannot_connect"

class SPS30ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Sensirion SPS30."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> SPS30OptionsFlow:
        """Return the options flow handler."""
        return SPS30OptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Collect I2C bus, address and scan interval."""
        errors: dict[str, str] = {}

        if user_input is not None:
            bus = int(user_input[CONF_BUS])
            scan_interval = int(user_input[CONF_SCAN_INTERVAL])
            try:
                addr = parse_i2c_address(user_input[CONF_ADDR])
                if not 0x03 <= addr <= 0x77:
                    raise ValueError("I2C address out of 7-bit range")
            except ValueError:
                errors[CONF_ADDR] = "invalid_address"
            else:
                error = await _async_validate_i2c(self.hass, bus, addr)
                if error:
                    errors["base"] = error
                else:
                    await self.async_set_unique_id(f"e_{bus}_{addr:02x}")
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title=DEFAULT_NAME,
                        data={
                            CONF_BUS: bus,
                            CONF_ADDR: addr,
                        },
                        options={
                            CONF_SCAN_INTERVAL: scan_interval,
                        },
                    )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_BUS, default=DEFAULT_BUS): _box_number(
                        min_value=0, max_value=10, step=1
                    ),
                    vol.Required(CONF_ADDR, default=f"0x{DEFAULT_ADDR:02x}"): str,
                    vol.Required(
                        CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL
                    ): _box_number(min_value=2, max_value=3600, step=1),
                }
            ),
            errors=errors,
        )

class SPS30OptionsFlow(OptionsFlowWithReload):
    """Handle options updates for an existing SPS30 entry."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Update scan interval."""
        if user_input is not None:
            return self.async_create_entry(
            title="",
            data={CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL])},
            )

        current_interval = self.config_entry.options.get(
            CONF_SCAN_INTERVAL,
            self.config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL, default=current_interval
                    ): _box_number(min_value=2, max_value=3600, step=1),
                }
            ),
        )
