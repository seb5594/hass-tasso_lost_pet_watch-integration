"""Configure a search area without requiring a TASSO account."""

import math

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback

from .const import DOMAIN
from .domain.profile import SearchProfile


def schema(defaults):
    """Use basic selectors supported by the oldest supported HA versions."""
    # Rejected NaN/Infinity inputs must never be echoed into a JSON form.
    defaults = {
        key: value
        for key, value in defaults.items()
        if not isinstance(value, float) or math.isfinite(value)
    }
    fields = {
        "latitude": (0.0, vol.Coerce(float)),
        "longitude": (0.0, vol.Coerce(float)),
        "radius_km": (20, vol.All(vol.Coerce(int), vol.Range(min=5, max=100))),
        "max_age_days": (90, vol.All(vol.Coerce(int), vol.Range(min=0, max=36500))),
        "interval_hours": (6, vol.All(vol.Coerce(int), vol.Range(min=1, max=24))),
        "max_pages": (100, vol.All(vol.Coerce(int), vol.Range(min=1, max=1000))),
        "species": ("", vol.In({"": "All", "1": "Dog", "2": "Cat", "SONSTIGE": "Other"})),
        "country": (1, vol.In({1: "Germany", -1: "Abroad"})),
        "sex": ("", vol.In({"": "All", "2": "Male", "3": "Female"})),
    }
    result = {
        vol.Required(key, default=defaults.get(key, default)): validator
        for key, (default, validator) in fields.items()
    }
    for key in ("postal_code_or_city", "breed", "color", "transponder", "notify_service"):
        result[vol.Optional(key, default=defaults.get(key, ""))] = str
    for key in (
        "require_image",
        "require_location",
        "include_without_coordinates",
        "with_chip",
        "with_tattoo",
        "without_identification",
        "only_without_coordinates",
        "persistent_notifications",
        "notify_initial",
    ):
        result[
            vol.Required(
                key,
                default=defaults.get(
                    key, key in ("require_image", "require_location", "include_without_coordinates")
                ),
            )
        ] = bool
    return vol.Schema(result)


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                profile = SearchProfile.from_mapping(user_input)
            except (ValueError, KeyError, TypeError):
                errors["base"] = "invalid_config"
            else:
                # Options can change a search area; compare its current configuration.
                if any(
                    SearchProfile.from_mapping({**entry.data, **entry.options}).fingerprint
                    == profile.fingerprint
                    for entry in self._async_current_entries()
                ):
                    return self.async_abort(reason="already_configured")
                return self.async_create_entry(
                    title=f"TASSO {profile.filters.latitude:.3f}, {profile.filters.longitude:.3f}",
                    data=user_input,
                )
        defaults = {"latitude": self.hass.config.latitude, "longitude": self.hass.config.longitude}
        return self.async_show_form(
            step_id="user", data_schema=schema(user_input or defaults), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return OptionsFlow(config_entry)


class OptionsFlow(config_entries.OptionsFlow):
    def __init__(self, entry):
        self._entry = entry

    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                SearchProfile.from_mapping(user_input)
            except (ValueError, KeyError, TypeError):
                errors["base"] = "invalid_config"
            else:
                return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=schema(user_input or {**self._entry.data, **self._entry.options}),
            errors=errors,
        )
