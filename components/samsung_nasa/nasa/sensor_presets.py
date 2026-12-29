from esphome.core import Lambda
from esphome.const import (
    CONF_DEFAULTS,
    CONF_LAMBDA,
    DEVICE_CLASS_DURATION,
    DEVICE_CLASS_POWER,
    ENTITY_CATEGORY_DIAGNOSTIC,
    ICON_COUNTER,
    ICON_FLASH,
    ICON_TIMELAPSE,
    STATE_CLASS_MEASUREMENT,
    STATE_CLASS_TOTAL_INCREASING,
    UNIT_KILOWATT,
    UNIT_PERCENT,
    UNIT_WATT,
)
from .const import *
from .sensors import ICON_ALERT, sensor_defaults, temp_sensor_defaults

ICON_DEFROST = "mdi:snowflake-melt"
ICON_GAUGE = "mdi:gauge"
ICON_VALVE = "mdi:valve"

# Presets that are only used with 'preset: true'. Unlike the entries of sensors.py they never change an
# existing sensor. Only messages whose meaning and scaling have been checked belong here.

def preset(label, defaults):
    return {
        NASA_LABEL: label,
        NASA_MODE: CONTROLLER_MODE_STATUS,
        CONF_DEFAULTS: defaults
    }

# kW = raw / 8.6 (raw unit 100 kcal/h), 32767 and 65535 = not available
def capacity_defaults():
    return sensor_defaults(
        unit_of_measurement=UNIT_KILOWATT,
        icon=ICON_FLASH,
        accuracy_decimals=2,
        state_class=STATE_CLASS_MEASUREMENT,
        entity_category=ENTITY_CATEGORY_DIAGNOSTIC,
        filters=[{CONF_LAMBDA: Lambda("return x >= 32767 ? NAN : x / 8.6f;")}]
    )

# Valve position in steps (0 - 2000), 65535 = not available
def valve_defaults():
    return sensor_defaults(
        icon=ICON_VALVE,
        state_class=STATE_CLASS_MEASUREMENT,
        entity_category=ENTITY_CATEGORY_DIAGNOSTIC,
        filters=[{CONF_LAMBDA: Lambda("return x == 65535 ? NAN : x;")}]
    )

sensor_presets = {
    # Error code of the outdoor unit. Without an error it can switch between 0 and 65535 all the time,
    # so 65535 is dropped and the last code stays.
    0x0202: preset("VAR_AD_ERROR_CODE1", sensor_defaults(
        icon=ICON_ALERT,
        entity_category=ENTITY_CATEGORY_DIAGNOSTIC,
        filters=[{"filter_out": 65535}]
    )),
    # Bus load of the device that sends it
    0x22F7: preset("VAR_NM___", sensor_defaults(
        unit_of_measurement=UNIT_PERCENT,
        icon=ICON_GAUGE,
        state_class=STATE_CLASS_MEASUREMENT,
        entity_category=ENTITY_CATEGORY_DIAGNOSTIC,
        filters=[{CONF_LAMBDA: Lambda("return x > 100 ? NAN : x;")}]
    )),
    # Telegrams the device has sent since it last reported this message (about every 190 s), not a voltage.
    # sensors.py keeps the old definition for existing sensors.
    0x24FC: preset("LVAR_NM___", sensor_defaults(
        icon=ICON_COUNTER,
        state_class=STATE_CLASS_MEASUREMENT,
        entity_category=ENTITY_CATEGORY_DIAGNOSTIC,
        filters=[{CONF_LAMBDA: Lambda("return x < 0 ? NAN : x;")}]
    )),
    # Outdoor temperature as known by the indoor unit
    0x420C: preset("NASA_INDOOR_OUTER_TEMP", temp_sensor_defaults()),
    # Estimated (not measured) power of the indoor unit including the heaters
    0x4401: preset("LVAR_IN___", sensor_defaults(
        unit_of_measurement=UNIT_WATT,
        icon=ICON_FLASH,
        device_class=DEVICE_CLASS_POWER,
        state_class=STATE_CLASS_MEASUREMENT,
        filters=[{CONF_LAMBDA: Lambda("return x < 0 ? NAN : x;")}]
    )),
    # Error code in the low 16 bits; bits 16-23 carry an additional value of unconfirmed meaning.
    # From 2^24 on a float no longer holds every raw value exactly, so the code would not be reliable.
    0x440F: preset("NASA_ERROR_INOUT", sensor_defaults(
        icon=ICON_ALERT,
        entity_category=ENTITY_CATEGORY_DIAGNOSTIC,
        filters=[{CONF_LAMBDA: Lambda("return x < 0 || x >= 16777216 ? NAN : (float) ((uint32_t) x & 0xFFFF);")}]
    )),
    # Step of the defrost (0 = none). 255 has only been seen from units that do not know the message.
    0x8062: preset("NASA_OUTDOOR_LOGICAL_DEFROST_STEP", sensor_defaults(
        icon=ICON_DEFROST,
        entity_category=ENTITY_CATEGORY_DIAGNOSTIC
    )),
    # Target condensing temperature in heating
    0x8225: preset("VAR_OUT___", temp_sensor_defaults()),
    0x8229: preset("VAR_OUT_LOAD_OUTEEV1", valve_defaults()),
    0x822E: preset("VAR_OUT_LOAD_EVIEEV", valve_defaults()),
    # Step of the defrost. 255 is a regular value: no defrost in progress
    0x8247: preset("NASA_OUTDOOR_DEFROST_STEP", sensor_defaults(
        icon=ICON_DEFROST,
        entity_category=ENTITY_CATEGORY_DIAGNOSTIC,
        filters=[{CONF_LAMBDA: Lambda("return x == 65535 ? NAN : x;")}]
    )),
    0x8278: preset("VAR_OUT_SENSOR_OCT1", temp_sensor_defaults()),
    # Same sensor as 0x821C
    0x8283: preset("VAR_OUT___", temp_sensor_defaults()),
    0x82A8: preset("VAR_OUT_CONTROL_IDU_TOTAL_ABSCAPA", capacity_defaults()),
    0x82A9: preset("VAR_OUT_CONTROL_IDU_TOTAL_ABSCAPA2", capacity_defaults()),
    0x82FC: preset("VAR_OUT_LOAD_EVI_SOL_EEV", valve_defaults()),
    # Operating hours of the compressor, stored in the EEPROM module of the outdoor unit
    0x8405: preset("NASA_OUTDOOR_COMP1_RUNNING_TIME", sensor_defaults(
        unit_of_measurement="h",
        icon=ICON_TIMELAPSE,
        device_class=DEVICE_CLASS_DURATION,
        state_class=STATE_CLASS_TOTAL_INCREASING,
        entity_category=ENTITY_CATEGORY_DIAGNOSTIC,
        filters=[{CONF_LAMBDA: Lambda("return x < 0 ? NAN : x;")}]
    )),
}
