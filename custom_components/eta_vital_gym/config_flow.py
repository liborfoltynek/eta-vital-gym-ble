"""Set up a scale via discovery or MAC address."""
import re

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import DOMAIN, MODEL
from .discovery import is_supported_scale

MAC = re.compile(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}")


def profile_schema(defaults):
    return {
        vol.Required("composition", default=defaults.get("composition", False)): bool,
        vol.Required("sex", default=defaults.get("sex", "male")): selector.SelectSelector(
            selector.SelectSelectorConfig(options=["male", "female"],
                                          mode=selector.SelectSelectorMode.DROPDOWN,
                                          translation_key="sex")),
        vol.Required("height_cm", default=defaults.get("height_cm", 170)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=90, max=220, step=1,
                                          mode=selector.NumberSelectorMode.BOX)),
        vol.Required("age", default=defaults.get("age", 18)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=18, max=99, step=1,
                                          mode=selector.NumberSelectorMode.BOX)),
    }


def normalize_profile(user_input):
    """Number selectors return floats; keep integer profile settings."""
    return {**user_input, "height_cm": int(user_input["height_cm"]),
            "age": int(user_input["age"])}


class EtaConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self.address = None

    async def async_step_bluetooth(self, discovery_info):
        if not is_supported_scale(discovery_info.name, discovery_info.address,
                                  discovery_info.manufacturer_data):
            return self.async_abort(reason="unsupported")
        self.address = discovery_info.address.upper()
        await self.async_set_unique_id(self.address)
        self._abort_if_unique_id_configured()
        self.context["title_placeholders"] = {"name": MODEL}
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="ETA Vital Gym", data={"address": self.address, **normalize_profile(user_input)})
        return self.async_show_form(step_id="confirm", data_schema=vol.Schema(profile_schema({})))

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            address = user_input["address"].strip().upper().replace("-", ":")
            if not MAC.fullmatch(address):
                errors["address"] = "invalid_address"
            else:
                await self.async_set_unique_id(address)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="ETA Vital Gym", data={**normalize_profile(user_input), "address": address})
        return self.async_show_form(step_id="user", data_schema=vol.Schema({
            vol.Required("address"): str, **profile_schema(user_input or {})
        }), errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return EtaOptionsFlow()


class EtaOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=normalize_profile(user_input))
        return self.async_show_form(step_id="init", data_schema=vol.Schema(
            profile_schema({**self.config_entry.data, **self.config_entry.options})))
