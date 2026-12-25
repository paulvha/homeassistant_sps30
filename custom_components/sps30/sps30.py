"""I2C reader for the Sensirion SPS30. """

from __future__ import annotations
import logging
from typing import Any
from time import sleep
import logging
import struct
import smbus2 as smbus
from smbus2 import i2c_msg
from .const import DEFAULT_ADDR, DEFAULT_BUS

_LOGGER = logging.getLogger(__name__)

# I2C commands
I2C_START_MEASUREMENT = [0x00, 0x10, 0x03 ,0x00] # IEEE754 float
I2C_STOP_MEASUREMENT = [0x01, 0x04]
I2C_READ_DATA_READY_FLAG = [0x02, 0x02]
I2C_READ_MEASURED_VALUES = [0x03, 0x00]
I2C_START_FAN_CLEANING = [0x56, 0x07]
I2C_SERIAL_NUMBER = [0xD0, 0x33]
I2C_FIRMWARE_VERSION = [0xD1, 0x00]
I2C_READ_STATUS_REGISTER = [0xD2, 0x06]
I2C_CLEAR_STATUS_REGISTER = [0xD2, 0x10]
I2C_RESET = [0xD3, 0x04]

# Length of response in bytes
NBYTES_READ_DATA_READY_FLAG = 3
NBYTES_MEASURED_VALUES_FLOAT = 60  # IEEE754 float
NBYTES_SERIAL_NUMBER = 48
NBYTES_FIRMWARE_VERSION = 3
NBYTES_READ_STATUS_REGISTER = 6

# Packet size including checksum byte [data1, data2, checksum]
PACKET_SIZE = 3

# Size of each measurement data packet (PMx) including checksum bytes, in bytes
SIZE_FLOAT = 6  # IEEE754 float

# SPS30 sensor-keys
MASS_CATEGORIES = ("v_MassPM1", "v_MassPM2", "v_MassPM4", "v_MassPM10")
COUNT_CATEGORIES = (
    "v_NumPM0",
    "v_NumPM1",
    "v_NumPM2",
    "v_NumPM4",
    "v_NumPM10",
)

# Status register
STATUS_SPEED_MASK = 1 << 21  # Bit 21: SPEED warning
STATUS_LASER_MASK = 1 << 5   # Bit 5: LASER error
STATUS_FAN_MASK = 1 << 4     # Bit 4: FAN error


def parse_i2c_address(value: object) -> int:
    """Parse a decimal or 0x-hex I2C address.

    Raises:
        ValueError: The value is empty or not numeric.
    """
    return int(str(value).strip(), 0)

def probe_device(
    i2c_bus: int,
    addr: int,
    retries: int = 15,
    delay: float = 0.2,
    ) -> dict[str, Any]:
        
    """Start the SPS30, wait until data is ready, read once, and close."""
    sps30 = SPS30(i2c_bus=i2c_bus, addr=addr)
    try:
        sps30.open()
        for _ in range(retries):
            data = sps30.read()
            if data:
                return data
            sleep(delay)
        return {}
    finally:
        sps30.close()

class SPS30:
    """Raw reader for the SPS30.  """

    def __init__(self, i2c_bus: int = DEFAULT_BUS, addr: int = DEFAULT_ADDR) -> None:
        self.addr = addr
        self._i2c_bus = i2c_bus
        self._bus: Any | None = None
        self._started = False               # to prevent IO errors after stop measurement
        self.result: dict[str, Any] = {}         # to prevent IO errors after stop measurement
                
    # SMB bus functions
    def open(self) -> None:
        """Open the I2C bus. Blocking; call from an executor.

        Raises:
            OSError: The bus device does not exist or cannot be opened.
        """
        if self._bus is None:
            self._bus = smbus.SMBus(self._i2c_bus)
            self.start_measurement()

    def close(self) -> None:
        """Close the I2C bus if it is open. Blocking; call from an executor."""
        if self._bus is not None:
            try:
                self.stop_measurement()
            finally:
                self._bus.close()
                self._bus = None
        
    # SPS30 read and write functions
    def read_sps30(self, length: int) -> list[int] | None:
        """ read from SPS30 bytes received to length """
        if self._bus is None:
            raise OSError(f"I2C bus {self._i2c_bus} is not open")
            
        if length % PACKET_SIZE != 0:
            raise ValueError(f"Length {length} must be a multiple of {PACKET_SIZE}")
               
        read_msg = i2c_msg.read(self.addr, length)
        self._bus.i2c_rdwr(read_msg)
        data = list(read_msg)
        
        for offset in range(0, length, PACKET_SIZE):
            if self._crc_calc(data[offset : offset + 2]) != data[offset + 2]:
                _LOGGER.debug("CRC error at byte offset %s", offset)
                return None

        return data
        
    def write_sps30(self, data: list) -> None:
        """ write command to SPS30 """
        if self._bus is None:
            raise OSError(f"I2C bus {self._i2c_bus} is not open")
            
        msg = i2c_msg.write(self.addr, data)
        self._bus.i2c_rdwr(msg)

    def write_read_sps30(self, cmd: list, length: int) -> list[int] | None:
        """ write command, stop-bit, and then read response """
        self.write_sps30(cmd)
        return self.read_sps30(length)


    # SPS30 instruction functions
    def start_measurement(self) -> None:
        """ start measurement in float """
        data = I2C_START_MEASUREMENT.copy()
        data.append(self._crc_calc(data[2:4]))
        self.write_sps30(data)
        sleep(1)
        self._started = True

    def stop_measurement(self) -> None:
        """Stop active measurement without closing the I2C bus."""
        self.write_sps30(I2C_STOP_MEASUREMENT)
        self._started = False
        
    def read_data_ready_flag(self) -> bool: 
        """ check that data is ready """
        data = self.write_read_sps30(I2C_READ_DATA_READY_FLAG, NBYTES_READ_DATA_READY_FLAG)
        if data is None:
            return False

        return True if data[1] == 1 else False
                   
    def read(self) -> dict[str, Any]:
        """Read all values and return a parsed dict."""
        if self._started == False:
            result1 = self.result.copy()
            result1["started"] = True     # indicate problem
            return result1
        
        if not self.read_data_ready_flag():
            return {}
        
        data = self.write_read_sps30(I2C_READ_MEASURED_VALUES, NBYTES_MEASURED_VALUES_FLOAT)
        if data is None:
            _LOGGER.debug("error during reading")
            return {}

        self.result = {}
        self.result.update(self._parse_float_blocks(data[:24], MASS_CATEGORIES))
        self.result.update(self._parse_float_blocks(data[24:54], COUNT_CATEGORIES))
        self.result.update(self._parse_float_blocks(data[54:60], ("v_TypParticleSize",)))
        
        status = self.read_status_register()
        if status is not None:
            self.result["v_StatusRegister"] = f"0x{status:08X}"
            self.result.update(self.decode_status_register(status))
        result1 = self.result.copy()
        result1["started"] = False   # indicated OK, no problem
        return result1

    def read_serial_number(self) -> str | None:
        """Read the ASCII serial number from the SPS30."""
        self.open()
        data = self.write_read_sps30(
            I2C_SERIAL_NUMBER,
            NBYTES_SERIAL_NUMBER,
        )
        if data is None:
            return None

        raw = bytes(
            byte
            for offset in range(0, NBYTES_SERIAL_NUMBER, PACKET_SIZE)
            for byte in data[offset : offset + 2]
        )
        serial = raw.split(b"\x00", 1)[0].decode("ascii", errors="ignore").strip()
        return serial or None

    def read_firmware(self) -> str | None:
        """Read the ASCII serial number from the SPS30."""
        self.open()
        data = self.write_read_sps30(
            I2C_FIRMWARE_VERSION,
            NBYTES_FIRMWARE_VERSION,
        )
        if data is None:
            return None

        return f"{data[0]}.{data[1]}"

    def read_status_register(self) -> int | None:
        """Read the 32-bit Device Status Register."""
        self.open()
        data = self.write_read_sps30(
            I2C_READ_STATUS_REGISTER,
            NBYTES_READ_STATUS_REGISTER,
        )
        if data is None:
            return None
        return (data[0] << 24) | (data[1] << 16) | (data[3] << 8) | data[4]

    #Button functions
    def start_fan_cleaning(self) -> None:
        """Start manual fan cleaning (takes about 10 seconds)."""
        self.open()
        self.write_sps30(I2C_START_FAN_CLEANING)

    def clear_status_register(self) -> None:
        """Clear latched flags in the Device Status Register."""
        self.open()
        self.write_sps30(I2C_CLEAR_STATUS_REGISTER)

    def reset(self) -> None:
        """Soft-reset the SPS30 and resume continuous measurement."""
        self.open()
        self.write_sps30(I2C_RESET)
        sleep(1)
        self.start_measurement()

    
    # parse functions
    @staticmethod
    def _parse_float_blocks(
        data: list[int],
        categories: tuple[str, ...],
    ) -> dict[str, float]:
        """Convert CRC-validated 6-byte SPS30 blocks into big-endian floats."""
        parsed: dict[str, float] = {}
        for block, name in enumerate(categories):
            offset = block * SIZE_FLOAT
            raw_bytes = bytes(
                (
                    data[offset],
                    data[offset + 1],
                    data[offset + 3],
                    data[offset + 4],
                )
            )
            value = struct.unpack(">f", raw_bytes)[0]
            
            parsed[name] = round(value, 3)
        return parsed

    @staticmethod
    def decode_status_register(status: int) -> dict[str, bool]:
        """Decode documented SPS30 status flags, ignoring reserved bits."""
        return {
            "speed_warning": bool(status & STATUS_SPEED_MASK),
            "laser_error": bool(status & STATUS_LASER_MASK),
            "fan_error": bool(status & STATUS_FAN_MASK),
        }    
    
    # supporting calculation function
    @staticmethod
    def _crc_calc(data: list) -> int:
        """ calculate CRC """
        crc = 0xFF
        for i in range(2):
            crc ^= data[i]
            for _ in range(8, 0, -1):
                if crc & 0x80:
                    crc = (crc << 1) ^ 0x31
                else:
                    crc = crc << 1
    
        # The checksum only contains 8-bit,
        # so the calculated value has to be masked with 0xFF
        return crc & 0x0000FF

