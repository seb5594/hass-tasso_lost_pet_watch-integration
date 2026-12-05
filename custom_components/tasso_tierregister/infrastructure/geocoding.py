"""Resolve public place labels for zones without making setup depend on geocoding."""

import asyncio

from aiohttp import ClientError, ClientTimeout
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from ..const import DOMAIN

_GEOCODING_KEY = f"{DOMAIN}_geocoding"
_REVERSE_URL = "https://nominatim.openstreetmap.org/reverse"
_USER_AGENT = (
    "TASSO-Tierregister-Home-Assistant "
    "(https://github.com/seb5594/hass-tasso_tierregister-integration)"
)


async def _async_address(hass, latitude: float, longitude: float) -> dict:
    """Cache reverse lookups and start at most one Nominatim request per second."""
    state = hass.data.setdefault(
        _GEOCODING_KEY, {"lock": asyncio.Lock(), "cache": {}, "next_at": 0.0}
    )
    key = (round(latitude, 6), round(longitude, 6))
    async with state["lock"]:
        loop = asyncio.get_running_loop()
        cached = state["cache"].get(key)
        if cached is not None and cached[1] > loop.time():
            return cached[0]
        await asyncio.sleep(max(0, state["next_at"] - loop.time()))
        state["next_at"] = loop.time() + 1
        address = {}
        try:
            session = async_get_clientsession(hass)
            async with session.get(
                _REVERSE_URL,
                params={"lat": f"{latitude:.6f}", "lon": f"{longitude:.6f}", "format": "jsonv2"},
                headers={"User-Agent": _USER_AGENT},
                timeout=ClientTimeout(total=5),
            ) as response:
                response.raise_for_status()
                payload = await response.json()
                if isinstance(payload, dict) and isinstance(payload.get("address"), dict):
                    address = payload["address"]
        except (
            ClientError,
            asyncio.TimeoutError,
            ValueError,
            AttributeError,
            RuntimeError,
            TypeError,
        ):
            pass
        # A failed lookup can recover later; successful labels rarely change at fixed coordinates.
        state["cache"][key] = (address, loop.time() + (86400 if address else 300))
        return address


def _place(address: dict) -> str:
    postcode = str(address.get("postcode") or "")
    locality = next(
        (
            str(address[key])
            for key in ("city", "town", "village", "municipality", "hamlet")
            if address.get(key)
        ),
        "",
    )
    return f"{postcode} {locality}".strip()


async def async_place_label(hass, latitude: float, longitude: float) -> str:
    """Return the postcode and locality expected by the place filter on the TASSO e.V. website."""
    return _place(await _async_address(hass, latitude, longitude))


async def async_address_label(hass, latitude: float, longitude: float) -> str:
    """Show a readable street and place for a Home Assistant zone when available."""
    address = await _async_address(hass, latitude, longitude)
    road = next(
        (str(address[key]) for key in ("road", "pedestrian", "residential") if address.get(key)),
        "",
    )
    street = " ".join(part for part in (road, str(address.get("house_number") or "")) if part)
    return ", ".join(part for part in (street, _place(address)) if part)
