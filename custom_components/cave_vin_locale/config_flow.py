"""Select existing Home Assistant entities for the cellar."""

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector


def schema(defaults):
    fields = {}
    for key, domain, device_class in (
        ("temperature", "sensor", "temperature"),
        ("humidity", "sensor", "humidity"),
        ("light", ["light", "switch"], None),
    ):
        opts = {"domain": domain}
        if device_class:
            opts["device_class"] = device_class
        field = (
            vol.Optional(key, description={"suggested_value": defaults[key]})
            if key in defaults
            else vol.Optional(key)
        )
        fields[field] = selector.EntitySelector(selector.EntitySelectorConfig(**opts))
    return vol.Schema(fields)


class CaveConfigFlow(config_entries.ConfigFlow, domain="cave_vin_locale"):
    async def async_step_user(self, user_input=None):
        self._async_abort_entries_match()
        if user_input is not None:
            return self.async_create_entry(title="Cave à vin", data=user_input)
        return self.async_show_form(step_id="user", data_schema=schema({}))

    async def async_step_reconfigure(self, user_input=None):
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            return self.async_update_reload_and_abort(entry, data=user_input)
        return self.async_show_form(
            step_id="reconfigure", data_schema=schema(entry.data)
        )
