"""Sensors for completed weigh-ins."""
from datetime import datetime

from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.core import callback
from homeassistant.helpers.entity import EntityCategory

from .const import DOMAIN
from .decoder import COMPOSITION_KEYS

FIELDS = [
    ("weight", "Mass", "kg", 2, "scale-bathroom"),
    ("pulse", "Pulse", "bpm", 0, "heart-pulse"),
    ("bmi", "BMI", None, 1, "human"),
    ("delta", "Weight change", "kg", 2, "delta"),
    ("measured", "Last measurement", None, None, "clock-outline"),
    ("composition_measured", "Last body composition", None, None, "clock-check-outline"),
    ("raw1", "Raw 1", None, 0, "pound"),
    ("raw2", "Raw 2", None, 0, "pound"),
    ("raw3", "Raw 3", None, 0, "pound"),
    ("impedance", "Estimated impedance", "Ω", 1, "flash"),
    ("fat", "Estimated body fat", "%", 1, "percent"),
    ("water", "Estimated body water", "%", 1, "water"),
    ("muscle", "Estimated muscle percentage", "%", 1, "arm-flex"),
    ("fat_kg", "Estimated fat mass", "kg", 1, "scale-bathroom"),
    ("lean", "Estimated lean mass", "kg", 1, "scale-bathroom"),
    ("muscle_kg", "Estimated muscle mass", "kg", 1, "arm-flex"),
]


class EtaSensor(SensorEntity):
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, hub, key, label, unit, precision, icon):
        self.hub = hub
        self.key = key
        self._attr_unique_id = f"{hub.address}_{key}"
        self._attr_translation_key = key
        self._attr_native_unit_of_measurement = unit
        self._attr_suggested_display_precision = precision
        self._attr_icon = "mdi:" + icon
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, hub.address)},
                                            manufacturer="ETA", model="7779 90000",
                                            name="ETA Vital Gym")
        if key == "weight":
            self._attr_device_class = SensorDeviceClass.WEIGHT
        if key in ("measured", "composition_measured"):
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
        if key in ("weight", "pulse", "bmi", *COMPOSITION_KEYS):
            self._attr_state_class = SensorStateClass.MEASUREMENT
        if key.startswith("raw"):
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
            self._attr_entity_registry_enabled_default = False

    @property
    def native_value(self):
        value = self.hub.measurements.values.get(self.key)
        if self.key in ("measured", "composition_measured") and value:
            return datetime.fromisoformat(value)
        return value

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(async_dispatcher_connect(self.hass, self.hub.signal, self._update))

    @callback
    def _update(self):
        self.async_write_ha_state()


async def async_setup_entry(hass, entry, async_add_entities):
    hub = entry.runtime_data
    async_add_entities([EtaSensor(hub, *field) for field in FIELDS])
