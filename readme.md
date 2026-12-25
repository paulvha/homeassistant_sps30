# Sensirion SPS30 for Home Assistant on Raspberry Pi

Monitor the [Sensirion SPS30](https://sensirion.com/products/catalog/SPS30) in Home Assistant.

UI config flow · proper device with associated entities · clear sensor name

This repository is the actively maintained continuation of the original project by [@paulvha](https://github.com/paulvha/homeassistant_sps30)

## Installation

### Marketplace (recommended)

1. **Settings → Marketplace → Custom repositories**
2. Select "Add from link" top right.
3. **Github link** `https://github.com/paulvha/homeassistant_sps30`
3. Search for **Sensirion SPS30** in Marketplace and install
4. Restart Home Assistant

### Manual

Copy `custom_components/sps30/` into your Home Assistant `custom_components` directory and restart.

## Configuration

1. **Settings → Devices & services → Add integration**
2. Search for **Sensirion SPS30**
3. Enter I2C bus (usually `1`) and address (default `0x69`)
4. On the next screen, set the device name (default **SPS30**) and optional area

The integration creates one **device** with the sensor, buttons and binary sensor attached.

## Entities

| Entity | Description |
|--------|-------------|
| **v_Num0** | Number PM0.5 concentration #/cm3 -- 0.3 to 0.5 μm |
| **v_Num1** | Number PM1.0 concentration #/cm3 -- 0.3 to 1.0 μm |
| **v_Num2** | Number PM2.5 concentration #/cm3 -- 0.3 to 2.5 μm |
| **v_Num4** | Number PM4.0 concentration #/cm3 -- 0.3 to 4.0 μm |
| **v_Num10** | Number PM10  concentration #/cm3 -- 0.3 to 10.0 μm |
| **v_Mass1** | Mass PM1 concentration μg/m3 -- 0.3 to 0.5 μm |
| **v_Mass2** | Mass PM2.5 concentration μg/m3 -- 0.3 to 0.5 μm |
| **v_Mass4** | Mass PM4.0 concentration μg/m3 -- 0.3 to 0.5 μm |
| **v_Mass10** | Mass PM10 concentration μg/m3 -- 0.3 to 0.5 μm |
| **v_TypParticleSize** | Average particle diameter in nm |
| **start_fan_cleaning** | Button to start fan cleaning |
| **clear_status_register** | Button to clear status register |
| **reset** | Button to reset sps30 |
| **v_Status_register** | Value from status register |
| **fan_speed_warning** | Warning from status register |
| **laser_error** | Error from status register |
| **fan_error** | Error from status register |

## Wiring
Sensor
```none
                                 Pin 1   Pin 5
                                   |       |
                                   V       V
.------------------------------------------------.
|                                .-----------.   |
|                                | x x x x x |   |
|                                '-----------'   |
|     []          []          []          []     |
'------------------------------------------------'
```

| Pin   Description | I2C |
|-------------------|-----|
| **1 Supply voltage 5V**| 5V / VDD |
| **2 I2C serial data input / output** | SDA |
| **3 I2C serial clock input** | SCL |
| **4 Interface select** | GND |
| **5 Ground** | GND |

In case the I2C is NOT connect to GPIO2 / GPIO3, SDA and SCL both need 10K pull-up resistors to 3v3.

## Enabling I2C

### Home Assistant OS

Follow the [official I2C instructions](https://www.home-assistant.io/common-tasks/os/#enable-i2c) or use the [HassOS I2C Configurator add-on](https://community.home-assistant.io/t/add-on-hassos-i2c-configurator/264167).

### Home Assistant Core / Raspberry Pi OS

See [i2c pinout](https://pinout.xyz/pinout/i2c) for more information on setting up I2C on RPI4 or RPi5

```bash
sudo raspi-config   # Interfacing Options → I2C → Yes

```

Scan for the device:

```bash
/usr/sbin/i2cdetect -y 1
```

Expected address for SPS30: **0x69**.

## versioning

### Version 1.1.0  December 2026
 * added sensor-stop button
 * fixed changing interval
 * update for typos

### Version 1.0.1.  December 2026
 * update for typos

### Version 1.0.0.  December 2026
 * Initial version

## Credits

- Original integration by [@paulvha](https://github.com/paulvha/homeassistant_sps30)
- Maintained by [@paulvha](https://github.com/paulvha/homeassistant_sps30)
- Modernization (config flow, device model, different files) with [chatgpt](https://chatgpt.com)

## License

MIT

