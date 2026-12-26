"""Local Bluetooth integration for ETA Vital Gym."""
from datetime import datetime, timezone
from time import monotonic

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .body_composition import BodyCompositionProfile, Sex
from .const import DOMAIN, MANUFACTURER_ID, PLATFORMS
from .decoder import Measurements


class Hub:
    def __init__(self, hass, entry, saved):
        self.hass = hass
        self.entry = entry
        self.address = entry.data["address"]
        settings = {**entry.data, **entry.options}
        profile = None
        if settings.get("composition"):
            profile = BodyCompositionProfile(Sex(settings["sex"]), settings["height_cm"], settings["age"])
        self.measurements = Measurements(self.address, profile, saved)
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}", private=True)
        self.signal = f"{DOMAIN}_{entry.entry_id}"
        self.cancel = None

    @callback
    def receive(self, info, change):
        if self.measurements.feed(info.manufacturer_data.get(MANUFACTURER_ID, b""),
                                  monotonic(), datetime.now(timezone.utc)):
            self.store.async_delay_save(lambda: self.measurements.values, 5)
            async_dispatcher_send(self.hass, self.signal)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}", private=True)
    hub = Hub(hass, entry, await store.async_load())
    entry.runtime_data = hub
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    hub.cancel = bluetooth.async_register_callback(
        hass, hub.receive, {"address": hub.address, "connectable": False},
        bluetooth.BluetoothScanningMode.PASSIVE)
    entry.async_on_unload(hub.cancel)
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    hub = entry.runtime_data
    await hub.store.async_save(hub.measurements.values)
    return True


async def async_remove_entry(hass, entry):
    await Store(hass, 1, f"{DOMAIN}.{entry.entry_id}", private=True).async_remove()
