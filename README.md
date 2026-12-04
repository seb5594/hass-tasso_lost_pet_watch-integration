<!-- header:begin (generated from project metadata) -->
<h1 align="center">
  <img src="https://raw.githubusercontent.com/seb5594/hass-tasso_tierregister-integration/main/custom_components/tasso_tierregister/brand/logo@2x.png" alt="TASSO Tierregister" width="327" height="160">
  <br>
  TASSO Tierregister
</h1>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=seb5594&amp;repository=hass-tasso_tierregister-integration&amp;category=integration"><img src="https://img.shields.io/static/v1?label=HACS%20%C2%B7%20Marketplace&amp;message=Add%20integration&amp;color=41BDF5&amp;logo=homeassistantcommunitystore&amp;logoColor=white&amp;style=for-the-badge" alt="HACS · Marketplace" height="28"></a>
  <a href="https://github.com/seb5594/hass-tasso_tierregister-integration/actions/workflows/compat.yml"><img src="https://img.shields.io/static/v1?label=home%20assistant&amp;message=%E2%89%A5%202021.11.5&amp;color=1877A5&amp;style=for-the-badge" alt="home assistant" height="28"></a><br>
  <a href="https://github.com/seb5594/hass-tasso_tierregister-integration/releases"><img src="https://img.shields.io/static/v1?label=integration%20version&amp;message=2026.12.04&amp;color=1877A5&amp;style=for-the-badge" alt="integration version" height="28"></a>
  <a href="https://github.com/seb5594/hass-tasso_tierregister-integration/releases"><img src="https://img.shields.io/github/downloads/seb5594/hass-tasso_tierregister-integration/latest/total?label=downloads&amp;color=1877A5&amp;style=for-the-badge" alt="downloads" height="28"></a><br>
  <a href="https://github.com/seb5594/hass-tasso_tierregister-integration/stargazers"><img src="https://img.shields.io/github/stars/seb5594/hass-tasso_tierregister-integration?label=stars&amp;style=flat" alt="stars" height="20"></a>
  <a href="https://github.com/seb5594/hass-tasso_tierregister-integration/forks"><img src="https://img.shields.io/github/forks/seb5594/hass-tasso_tierregister-integration?label=forks&amp;style=flat" alt="forks" height="20"></a>
  <a href="https://github.com/seb5594/hass-tasso_tierregister-integration/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/seb5594/hass-tasso_tierregister-integration/ci.yml?branch=main&amp;label=checks&amp;style=flat" alt="checks" height="20"></a>
  <img src="https://img.shields.io/static/v1?label=tests&amp;message=2%20passed&amp;color=2F855A&amp;style=flat" alt="tests" height="20">
  <a href="https://github.com/seb5594/hass-tasso_tierregister-integration/issues"><img src="https://img.shields.io/github/issues/seb5594/hass-tasso_tierregister-integration?label=issues&amp;style=flat" alt="issues" height="20"></a><br>
  <a href="https://paypal.me/seb5594"><img src="https://img.shields.io/static/v1?label=Support&amp;message=PayPal&amp;color=0070BA&amp;logo=paypal&amp;logoColor=white&amp;style=for-the-badge" alt="PayPal" height="24"></a>
  <a href="https://buymeacoffee.com/seb5594"><img src="https://raw.githubusercontent.com/seb5594/Home-Assistant-Apps/473dc258f963096745aac327df54950eb9b59066/.github/assets/support-beer.svg" alt="Buy me a beer" height="24"></a><br>
  <a href="https://github.com/seb5594/hass-tasso_tierregister-integration#license"><img src="https://img.shields.io/github/license/seb5594/hass-tasso_tierregister-integration?label=license&amp;style=flat" alt="license" height="20"></a>
</p>
<!-- header:end -->

![TASSO Tierregister logo](custom_components/tasso_tierregister/brand/logo@2x.png)

Find public missing-pet notices from **TASSO e.V.** near a chosen location. This independent
community integration is not affiliated with TASSO and does not access private owner data.

[Deutsch](README.de.md) · [Python library](https://github.com/seb5594/aiotasso_tierregister)

> [!WARNING]
> **A personal message to anyone who believes black cats bring bad luck:**
>
> I created this project to help missing animals find their way home. Black cats deserve just as much love and protection as any other animal.
>
> If you even think about abusing this tool for fun, out of boredom, or because of superstition to hunt black cats or hurt them: Keep your damn hands off it! And may Satan haunt you in your sleep when you least expect it and make your life hell on earth!!!
>
> **Help these animals. They are scared enough already.**

## Installation

After the first release, add `https://github.com/seb5594/hass-tasso_tierregister-integration`
as a **custom integration repository** in HACS, download it and restart Home Assistant.
Then open **Settings → Devices & services → Add integration → TASSO Tierregister**.
HACS default-catalog inclusion is a separate review and is not claimed here.

For manual installation, copy `custom_components/tasso_tierregister` to your config directory
and restart. Version 2026.12.03 installs the library from an immutable GitHub commit archive so installation works independently of PyPI publication. GitHub must be reachable during installation. For local development, install the library wheel into the HA test environment.

Setup uses a short two-field form. Select a Home Assistant zone (Home is preselected) and a search radius. Breed, color, identification and notification filters remain available in the integration options.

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

## Dashboard card

The included Lovelace card shows nearby missing pets, a swipe-friendly photo gallery and
links to the official reporting page and hotline. Add `/tasso-tierregister-card.js` as a
Dashboard JavaScript module and select the `TASSO Tierregister` custom card. Its visual
editor configures animal types, maximum age and distance, and four layouts. See
[dashboard examples](docs/dashboards.md).

In the integration options, `notify_services` accepts comma-separated notify services.
`notification_actions` uses Home Assistant's visual action editor. Each action uses
`action` and optional `data`, for example:

```json
[{"action":"script.turn_on","data":{"entity_id":"script.pet_alert","variables":{"title":"{{ title }}","message":"{{ message }}"}}}]
```

The two documented variables are replaced inside nested action data. Enabling delivery
to any notify service or action also creates a persistent Home Assistant notification.
The initial scan still establishes a quiet baseline by default.

<!-- support:begin (generated, shared text) -->
## Say thanks ☕

I spend a lot of my free time building these projects because I genuinely enjoy turning new Home Assistant ideas into something useful and sharing them with the community. Many of the smart home gadgets I buy end up here sooner or later – preferably local and cloud-free! As much as I enjoy it, there is still a lot of time and work behind each project.

If you like one of my projects or it makes your everyday life a little easier, a GitHub star ⭐, feedback or a hot drink for my next sleepless night would mean a lot to me. Every bit of support keeps me motivated to bring more ideas to life!

[![PayPal](https://img.shields.io/static/v1?label=Support&message=PayPal&color=0070BA&logo=paypal&logoColor=white&style=for-the-badge)](https://paypal.me/seb5594) [![Buy me a beer](https://raw.githubusercontent.com/seb5594/Home-Assistant-Apps/473dc258f963096745aac327df54950eb9b59066/.github/assets/support-beer.svg)](https://buymeacoffee.com/seb5594)
<!-- support:end -->

<!-- license:begin (generated from the license file) -->
## License

[![license](https://img.shields.io/static/v1?label=license&message=Apache-2.0&color=5B6770&style=flat)](LICENSE)

Published under the [Apache License 2.0](LICENSE).
<!-- license:end -->
