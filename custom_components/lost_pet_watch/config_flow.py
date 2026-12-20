"""Configure a search area without requiring an account with TASSO e.V."""

import asyncio
import math
import re

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import MAJOR_VERSION, MINOR_VERSION
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import DOMAIN, INTEGRATION_NAME, LEGACY_DOMAIN, LEGACY_ENTRY_ID, normalize_entry_title
from .domain.profile import SearchProfile
from .infrastructure.geocoding import async_address_label, async_place_label
from .migration import unmigrated_entries

_ZONE_LABEL_BUDGET_SECONDS = 10
# Required selects cannot submit an empty string in the HA frontend.
_ALL_FILTERS = "__all__"
_FILTER_KEYS = ("species", "sex")


def _entry_fingerprint(entry):
    """Return a configured search fingerprint, skipping malformed legacy records."""
    try:
        return SearchProfile.from_mapping({**entry.data, **entry.options}).fingerprint
    except (ValueError, KeyError, TypeError):
        return None


def schema(defaults, *, offer_lookup=False):
    """Use basic selectors supported by the oldest supported HA versions."""
    # Rejected NaN/Infinity inputs must never be echoed into a JSON form.
    defaults = {
        key: value
        for key, value in defaults.items()
        if not isinstance(value, float) or math.isfinite(value)
    }
    for key in _FILTER_KEYS:
        if defaults.get(key, "") == "":
            defaults[key] = _ALL_FILTERS
    fields = {
        "latitude": (0.0, vol.Coerce(float)),
        "longitude": (0.0, vol.Coerce(float)),
        "radius_km": (20, vol.All(vol.Coerce(int), vol.Range(min=5, max=100))),
        "max_age_days": (90, vol.All(vol.Coerce(int), vol.Range(min=0, max=36500))),
        "interval_hours": (6, vol.All(vol.Coerce(int), vol.Range(min=1, max=24))),
        "max_pages": (100, vol.All(vol.Coerce(int), vol.Range(min=1, max=1000))),
        "species": (
            _ALL_FILTERS,
            vol.In({_ALL_FILTERS: "All", "1": "Dog", "2": "Cat", "SONSTIGE": "Other"}),
        ),
        "country": (1, vol.In({1: "Germany", -1: "Abroad"})),
        "sex": (_ALL_FILTERS, vol.In({_ALL_FILTERS: "All", "2": "Male", "3": "Female"})),
    }
    result = {
        vol.Required(key, default=defaults.get(key, default)): validator
        for key, (default, validator) in fields.items()
    }
    result[vol.Optional("postal_code_or_city", default=defaults.get("postal_code_or_city", ""))] = (
        str
    )
    if offer_lookup:
        result[vol.Optional("lookup_place", default=defaults.get("lookup_place", False))] = bool
    for key in (
        "breed",
        "color",
        "transponder",
        "notify_service",
        "notify_services",
    ):
        result[vol.Optional(key, default=defaults.get(key, ""))] = str
    # HA 2021 exposes selector metadata but cannot validate selector objects in flows.
    visual_actions = (MAJOR_VERSION, MINOR_VERSION) >= (2022, 8)
    actions_default = [] if visual_actions else "[]"
    result[
        vol.Optional(
            "notification_actions", default=defaults.get("notification_actions", actions_default)
        )
    ] = selector.ActionSelector() if visual_actions else str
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


def zone_options(hass):
    """Return all usable zones even when an address lookup is unavailable."""
    options = {}
    for state in hass.states.async_all("zone"):
        raw_latitude = state.attributes.get("latitude")
        raw_longitude = state.attributes.get("longitude")
        if isinstance(raw_latitude, bool) or isinstance(raw_longitude, bool):
            continue
        try:
            latitude = float(raw_latitude)
            longitude = float(raw_longitude)
        except (TypeError, ValueError, OverflowError):
            continue
        if not (
            math.isfinite(latitude)
            and math.isfinite(longitude)
            and -90 <= latitude <= 90
            and -180 <= longitude <= 180
        ):
            continue
        name = state.name or state.entity_id.removeprefix("zone.")
        options[state.entity_id] = f"{name} ({latitude:.4f}, {longitude:.4f})"
    if not options:
        options["__home__"] = "Home"
    return options


async def async_zone_options(hass):
    """Enrich zone labels with addresses, within a bounded form-loading budget."""
    options = zone_options(hass)
    deadline = asyncio.get_running_loop().time() + _ZONE_LABEL_BUDGET_SECONDS
    for zone_id in options:
        if zone_id == "__home__":
            name = hass.config.location_name or "Home"
            latitude, longitude = hass.config.latitude, hass.config.longitude
        else:
            state = hass.states.get(zone_id)
            if state is None:
                continue
            name = state.name or state.entity_id.removeprefix("zone.")
            address = state.attributes.get("address")
            if isinstance(address, str) and address.strip():
                options[zone_id] = f"{name} · {address.strip()}"
                continue
            try:
                latitude = float(state.attributes["latitude"])
                longitude = float(state.attributes["longitude"])
            except (KeyError, TypeError, ValueError, OverflowError):
                continue
            if not (math.isfinite(latitude) and math.isfinite(longitude)):
                continue
        remaining = deadline - asyncio.get_running_loop().time()
        if remaining <= 0:
            break
        try:
            address = await asyncio.wait_for(
                async_address_label(hass, latitude, longitude), timeout=remaining
            )
        except asyncio.TimeoutError:
            break
        if address:
            options[zone_id] = f"{name} · {address}"
    return options


def setup_schema(defaults, zones):
    """Keep the first-time setup short and defer filters to the options screen."""
    zone = defaults.get("zone_entity_id", "zone.home")
    if zone not in zones:
        zone = "zone.home" if "zone.home" in zones else next(iter(zones))
    return vol.Schema(
        {
            vol.Required("zone_entity_id", default=zone): vol.In(zones),
            vol.Required("radius_km", default=defaults.get("radius_km", 20)): vol.All(
                vol.Coerce(int), vol.Range(min=5, max=100)
            ),
        }
    )


def field_errors(data):
    """Identify common invalid inputs in the fields that caused them."""
    errors = {}
    for key, bound in (("latitude", 90), ("longitude", 180)):
        try:
            valid = -bound <= float(data[key]) <= bound
        except (KeyError, TypeError, ValueError, OverflowError):
            valid = False
        if not valid:
            errors[key] = "invalid_coordinates"
    if data.get("radius_km", 20) not in range(5, 101, 5):
        errors["radius_km"] = "invalid_radius"
    chip = data.get("transponder", "")
    if chip and (not chip.isascii() or not chip.isdigit() or len(chip) not in (10, 12, 15)):
        errors["transponder"] = "invalid_transponder"
    target = data.get("notify_service", "").strip()
    if target and not re.fullmatch(r"notify\.[a-z0-9_]+", target):
        errors["notify_service"] = "invalid_notify"
    return errors


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):  # type: ignore[call-arg]
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if user_input is not None and "setup_mode" in user_input:
            if user_input["setup_mode"] == "import_legacy":
                return await self.async_step_import_legacy()
            return await self._show_new_search_form("new_search")

        legacy_entries = unmigrated_entries(self.hass)
        if legacy_entries:
            if hasattr(self, "async_show_menu"):
                if user_input is None:
                    return self.async_show_menu(
                        step_id="user",
                        menu_options=["import_legacy", "new_search"],
                    )
            elif user_input is None:
                # The menu flow helper was added after the oldest HA releases we support.
                return self.async_show_form(
                    step_id="user",
                    data_schema=vol.Schema(
                        {
                            vol.Required("setup_mode", default="import_legacy"): vol.In(
                                {
                                    "import_legacy": "Import an existing search",
                                    "new_search": "Set up a new search",
                                }
                            )
                        }
                    ),
                )
        elif user_input is None:
            return await self._show_new_search_form("user")
        if user_input is None:
            return await self._show_new_search_form("user")

        return await self._create_new_search(user_input)

    async def async_step_new_search(self, user_input=None):
        if user_input is None:
            return await self._show_new_search_form("new_search")
        return await self._create_new_search(user_input)

    async def _show_new_search_form(self, step_id):
        return self.async_show_form(
            step_id=step_id,
            data_schema=setup_schema({}, await async_zone_options(self.hass)),
        )

    async def _create_new_search(self, user_input):
        errors: dict[str, str] = {}
        data = dict(user_input)
        zone_id = data.pop("zone_entity_id", "")
        latitude: float | None = None
        longitude: float | None = None
        zone_name = ""
        if zone_id == "__home__":
            latitude = self.hass.config.latitude
            longitude = self.hass.config.longitude
            zone_name = self.hass.config.location_name or "Home"
        else:
            zone = self.hass.states.get(zone_id)
            if zone:
                latitude = zone.attributes.get("latitude")
                longitude = zone.attributes.get("longitude")
                zone_name = zone.name or zone.entity_id.removeprefix("zone.")
        if latitude is None or longitude is None:
            errors = {"zone_entity_id": "invalid_zone"}
        else:
            data["latitude"] = latitude
            data["longitude"] = longitude
            try:
                profile = SearchProfile.from_mapping(data)
            except (ValueError, KeyError, TypeError):
                errors = field_errors(data) or {"base": "invalid_config"}
            else:
                label = await async_place_label(self.hass, latitude, longitude)
                if label and not data.get("postal_code_or_city", "").strip():
                    data["postal_code_or_city"] = label
                    profile = SearchProfile.from_mapping(data)
                # Imported legacy entries count too, so normal setup cannot duplicate them.
                current_entries = [
                    *self._async_current_entries(),
                    *self.hass.config_entries.async_entries(LEGACY_DOMAIN),
                ]
                if any(
                    _entry_fingerprint(entry) == profile.fingerprint for entry in current_entries
                ):
                    return self.async_abort(reason="already_configured")
                return self.async_create_entry(
                    title=f"{INTEGRATION_NAME} · {zone_name}" + (f" · {label}" if label else ""),
                    data=data,
                )
        return self.async_show_form(
            step_id="new_search" if unmigrated_entries(self.hass) else "user",
            data_schema=setup_schema(user_input, await async_zone_options(self.hass)),
            errors=errors,
        )

    async def async_step_import_legacy(self, user_input=None):
        """Import one old search area without asking the user to enter it again."""
        choices = {
            entry.entry_id: f"{entry.title} ({entry.entry_id[:8]})"
            for entry in unmigrated_entries(self.hass)
        }
        if not choices:
            return self.async_abort(reason="legacy_not_found")
        if user_input is None:
            return self.async_show_form(
                step_id="import_legacy",
                data_schema=vol.Schema({vol.Required("legacy_entry_id"): vol.In(choices)}),
            )

        legacy_entry = self.hass.config_entries.async_get_entry(user_input.get("legacy_entry_id"))
        if legacy_entry is None or legacy_entry.entry_id not in choices:
            return self.async_show_form(
                step_id="import_legacy",
                data_schema=vol.Schema({vol.Required("legacy_entry_id"): vol.In(choices)}),
                errors={"legacy_entry_id": "legacy_not_found"},
            )

        if any(
            entry.data.get(LEGACY_ENTRY_ID) == legacy_entry.entry_id
            for entry in self._async_current_entries()
        ):
            return self.async_abort(reason="already_imported")

        try:
            SearchProfile.from_mapping({**legacy_entry.data, **legacy_entry.options})
        except (ValueError, KeyError, TypeError):
            return self.async_abort(reason="legacy_invalid")

        await self.async_set_unique_id(f"{LEGACY_DOMAIN}:{legacy_entry.entry_id}")
        self._abort_if_unique_id_configured()
        data = dict(legacy_entry.data)
        data[LEGACY_ENTRY_ID] = legacy_entry.entry_id
        title = normalize_entry_title(legacy_entry.title or "")
        return self.async_create_entry(
            title=title,
            data=data,
            options=dict(legacy_entry.options),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return OptionsFlow(config_entry)


class OptionsFlow(config_entries.OptionsFlow):
    def __init__(self, entry):
        self._entry = entry

    async def async_step_init(self, user_input=None):
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input = dict(user_input)
            for key in _FILTER_KEYS:
                if user_input.get(key) == _ALL_FILTERS:
                    user_input[key] = ""
            try:
                SearchProfile.from_mapping(user_input)
            except (ValueError, KeyError, TypeError):
                errors = field_errors(user_input) or {"base": "invalid_config"}
            else:
                return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=schema(user_input or {**self._entry.data, **self._entry.options}),
            errors=errors,
        )
