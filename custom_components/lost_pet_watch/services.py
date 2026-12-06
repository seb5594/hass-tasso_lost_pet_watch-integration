"""Read-only helpers; sightings remain an explicit action on the TASSO e.V. website."""

import inspect

import voluptuous as vol
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from lost_pet_watch_api import (
    TassoError,
    create_sighting_draft,
    validate_identifier,
    validate_snr,
)

from .const import (
    DOMAIN,
    EVENT_ACTION_RESULT,
    LEGACY_DOMAIN,
    LEGACY_EVENT_ACTION_RESULT,
)


def notice_number(value):
    """Reject invalid notice identifiers before any gateway call."""
    try:
        return validate_snr(value)
    except ValueError as error:
        raise vol.Invalid(str(error)) from error


@callback
def async_register_services(hass):
    registration_key = f"{DOMAIN}_services_registered"
    if hass.data.get(registration_key):
        return

    async def handle(call):
        try:
            if call.service == "validate_identifier":
                result = validate_identifier(call.data["kind"], call.data["identifier"])
            elif call.service == "sighting_draft":
                result = create_sighting_draft(call.data["snr"], call.data["location_note"])
            else:
                coordinator = hass.data.get(DOMAIN, {}).get(call.data["entry_id"])
                if coordinator is None:
                    raise HomeAssistantError("Search area is not loaded")
                if call.service == "refresh":
                    await coordinator.async_refresh()
                    if not coordinator.last_update_success:
                        raise HomeAssistantError("The search could not be refreshed")
                    result = {"success": True, "matching_count": len(coordinator.data.reports)}
                else:
                    result = (
                        await coordinator.monitor.gateway.get_report(call.data["snr"])
                    ).to_dict()
        except (ValueError, TassoError) as error:
            raise HomeAssistantError(str(error)) from error
        if getattr(call, "return_response", False):
            return result
        result_payload = {"action": call.service, "result": result}
        hass.bus.async_fire(EVENT_ACTION_RESULT, result_payload)
        hass.bus.async_fire(LEGACY_EVENT_ACTION_RESULT, result_payload)
        return None

    options = {}
    if "supports_response" in inspect.signature(hass.services.async_register).parameters:
        from homeassistant.core import SupportsResponse

        options["supports_response"] = SupportsResponse.OPTIONAL
    definitions = {
        "validate_identifier": {
            vol.Required("identifier"): str,
            vol.Required("kind"): vol.In(["transponder", "tkn"]),
        },
        "sighting_draft": {
            vol.Required("snr"): vol.All(str, notice_number),
            vol.Required("location_note"): vol.All(str, str.strip, vol.Length(min=1)),
        },
        "refresh": {vol.Required("entry_id"): vol.All(str, str.strip, vol.Length(min=1))},
        "get_report": {
            vol.Required("entry_id"): vol.All(str, str.strip, vol.Length(min=1)),
            vol.Required("snr"): vol.All(str, notice_number),
        },
    }
    for service_domain in (DOMAIN, LEGACY_DOMAIN):
        for name, fields in definitions.items():
            if service_domain == LEGACY_DOMAIN and hass.services.has_service(service_domain, name):
                # The old integration registered process-wide handlers that outlive entry unload.
                # Replace them so existing service calls resolve against migrated entries.
                hass.services.async_remove(service_domain, name)
            if not hass.services.has_service(service_domain, name):
                hass.services.async_register(
                    service_domain, name, handle, schema=vol.Schema(fields), **options
                )
    hass.data[registration_key] = True
