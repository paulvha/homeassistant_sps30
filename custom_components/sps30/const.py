"""Constants for the Sensirion SPS30 integration."""
from __future__ import annotations

DOMAIN = "sps30"
DEFAULT_NAME = "SPS30"

CONF_BUS = "i2c_bus"
CONF_ADDR = "addr"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_BUS = 1
DEFAULT_ADDR = 0x69
DEFAULT_SCAN_INTERVAL = 30
