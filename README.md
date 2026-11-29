# TASSO Tierregister for Home Assistant

Find public missing-pet notices from **TASSO e.V.** near a chosen location. This independent
community integration is not affiliated with TASSO and does not access private owner data.

[Deutsch](README.de.md) · [Python library](https://github.com/seb5594/aiotasso_tierregister)

## Installation

After the first release, add `https://github.com/seb5594/hass-tasso_tierregister-integration`
as a **custom integration repository** in HACS, download it and restart Home Assistant.
Then open **Settings → Devices & services → Add integration → TASSO Tierregister**.
HACS default-catalog inclusion is a separate review and is not claimed here.

For manual installation, copy `custom_components/tasso_tierregister` to your config directory
and restart. The pinned `aiotasso-tierregister==0.1.0` dependency must be published on PyPI
first. For local development, install the library wheel into the HA test environment.

## Search and entities

The default search uses your HA home coordinates, a 20 km radius, loss dates within the
last 90 days, all species, a real photo, and a six-hour update interval. Configure several
areas by adding more entries. Options allow 5–100 km in steps of five, date limit
(`0` means unlimited), species, breed, sex, color, identification flags, and a notify service.
Country and postcode/city are passed to TASSO together with the chosen center.

- **Matching pets sensor:** count and compact `reports` summaries for dashboard lists.
- **Latest pet sensor:** full public profile of the first notice in the result order,
  including loss information, photos, description, masked identification and poster link.
- **Map markers:** one per notice with actual TASSO coordinates. Their state is distance
  from the HA home; `distance_km` is distance from the configured search center.
- **Latest pet image:** on HA 2023.7 and newer. Older versions still expose `entity_picture`
  on sensors and markers for picture cards.

Regional results without coordinates remain in the list by default, with unknown distance
and no marker. Their radius cannot be independently verified. No coordinates are fabricated.
With a finite age limit, notices without a loss date are excluded. Dates are interpreted
as calendar dates in HA's configured timezone.

## Notifications and automations

The first successful search establishes a baseline without notifications. Enable
`notify_initial` only if you want notifications for every initial match. Later new SNRs
emit `tasso_tierregister_new_report` with `entry_id` and the full public profile.
Optional persistent notifications and `notify.mobile_app_…` include photo, details and link.

```yaml
alias: New missing pet nearby
trigger:
  - platform: event
    event_type: tasso_tierregister_new_report
action:
  - service: notify.mobile_app_phone
    data:
      title: "Missing: {{ trigger.event.data.name }}"
      message: "{{ trigger.event.data.loss_location }} — {{ trigger.event.data.detail_url }}"
      data:
        image: "{{ trigger.event.data.primary_image_url }}"
```

Notice identifiers and last-seen dates are persisted. Restarts do not repeat notifications;
changing search filters establishes a new baseline. Failed or incomplete scans preserve
the previous data and history and mark entities unavailable. Old markers are removed only
after a complete successful scan. Delivery failures are logged; delivery is best-effort,
without an automatic resend queue or exactly-once guarantee across process crashes.

## Read-only actions

| Action | Inputs | Result |
| --- | --- | --- |
| `tasso_tierregister.refresh` | `entry_id` | Refresh the selected area now |
| `tasso_tierregister.get_report` | `entry_id`, `snr` | Public notice details |
| `tasso_tierregister.validate_identifier` | `kind` (`transponder` or `tkn`), `identifier` | Local syntax only; never proof of registration |
| `tasso_tierregister.sighting_draft` | `snr`, `location_note` | Local draft and official notice link; nothing submitted |

Modern HA supports action responses. On older versions, and when no response is requested,
results emit `tasso_tierregister_action_result`. Complete sightings on the official website. Latest-pet attributes, sighting drafts and
new-notice events also include `reporting_links` for TKN/transponder lookup, missing/found/
recovered animals and the TASSO hotline.

## Maintenance and compatibility

This adapter reads HTML; there is no supported public TASSO search API. The site's robots.txt
excludes these paths. The project owner explicitly chose the read-only HTML adapter despite
that directive; this is not permission or endorsement from TASSO. Keep polling conservative.
A search is limited to 100 pages by default; if that cannot cover the selected date window,
increase the budget or narrow the search. Incomplete scans are not silently accepted.

The [protocol analysis](https://github.com/seb5594/aiotasso_tierregister/blob/main/docs/protocol.md)
describes observed parameters, placeholders, pagination and error handling.
[Architecture](docs/architecture.md), [development and release](docs/development.md), and
[dashboard examples](docs/dashboards.md) explain the implementation.

The shared `seb5594/hass-workflows` engine supplies packaging, HACS validation and the
rolling five-year HA test matrix, including current stable and preview releases. Additional
checks cover Ruff, mypy, ≥95% runtime coverage and hassfest. Compatibility claims are based
on executed tests; they do not imply every intervening patch version has been tested.

Diagnostics export only operational counts and limits. Public notice data and image links
appear in entity states and may therefore be retained by HA Recorder. For shorter retention,
exclude these entities from Recorder in your HA configuration. Removing a config entry
removes this integration's stored baseline; it does not delete Recorder history.
