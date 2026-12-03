"""Resolve an optional place label for the configured search center."""

import asyncio

from aiohttp import ClientError, ClientTimeout
from homeassistant.helpers.aiohttp_client import async_get_clientsession


async def async_place_label(hass, latitude: float, longitude: float) -> str:
    """Look up a postcode and locality without making setup depend on the provider."""
    try:
        session = async_get_clientsession(hass)
        async with session.get(
            "https://nominatim.openstreetmap.org/reverse",
            params={"lat": f"{latitude:.3f}", "lon": f"{longitude:.3f}", "format": "jsonv2"},
            headers={
                "User-Agent": "TASSO-Tierregister-Home-Assistant "
                "(https://github.com/seb5594/hass-tasso_tierregister-integration)"
            },
            timeout=ClientTimeout(total=5),
        ) as response:
            response.raise_for_status()
            address = (await response.json()).get("address", {})
            postcode = address.get("postcode", "")
            locality = next(
                (
                    address[key]
                    for key in ("city", "town", "village", "municipality")
                    if address.get(key)
                ),
                "",
            )
            return f"{postcode} {locality}".strip()
    except (ClientError, asyncio.TimeoutError, ValueError, AttributeError, RuntimeError, TypeError):
        return ""
