<!-- header:begin (generated from project metadata) -->
<h1 align="center">
  <img src="https://raw.githubusercontent.com/seb5594/hass-tasso_lost_pet_watch-integration/main/custom_components/lost_pet_watch/brand/logo@2x.png" alt="TASSO Lost Pet Watch" width="327" height="160">
  <br>
  TASSO Lost Pet Watch
</h1>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=seb5594&amp;repository=hass-tasso_lost_pet_watch-integration&amp;category=integration"><img src="https://img.shields.io/static/v1?label=HACS%20%C2%B7%20Marketplace&amp;message=Add%20integration&amp;color=41BDF5&amp;logo=homeassistantcommunitystore&amp;logoColor=white&amp;style=for-the-badge" alt="HACS · Marketplace" height="28"></a>
  <a href="https://github.com/seb5594/hass-tasso_lost_pet_watch-integration/actions/workflows/compat.yml"><img src="https://img.shields.io/static/v1?label=home%20assistant&amp;message=%E2%89%A5%202021.12.10&amp;color=1877A5&amp;style=for-the-badge" alt="home assistant" height="28"></a><br>
  <a href="https://github.com/seb5594/hass-tasso_lost_pet_watch-integration/releases/tag/2026.12.06.3"><img src="https://img.shields.io/static/v1?label=integration%20version&amp;message=2026.12.06.3&amp;color=1877A5&amp;style=for-the-badge" alt="integration version" height="28"></a>
  <a href="https://github.com/seb5594/hass-tasso_lost_pet_watch-integration/releases"><img src="https://img.shields.io/github/downloads/seb5594/hass-tasso_lost_pet_watch-integration/2026.12.06.3/total?label=downloads&amp;color=1877A5&amp;style=for-the-badge" alt="downloads" height="28"></a><br>
  <a href="https://github.com/seb5594/hass-tasso_lost_pet_watch-integration/stargazers"><img src="https://img.shields.io/github/stars/seb5594/hass-tasso_lost_pet_watch-integration?label=stars&amp;style=flat" alt="stars" height="20"></a>
  <a href="https://github.com/seb5594/hass-tasso_lost_pet_watch-integration/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/seb5594/hass-tasso_lost_pet_watch-integration/ci.yml?branch=main&amp;label=checks&amp;style=flat" alt="checks" height="20"></a>
  <img src="https://img.shields.io/static/v1?label=tests&amp;message=6%20passed&amp;color=2F855A&amp;style=flat" alt="tests" height="20">
  <a href="https://github.com/seb5594/hass-tasso_lost_pet_watch-integration/issues"><img src="https://img.shields.io/github/issues/seb5594/hass-tasso_lost_pet_watch-integration?label=issues&amp;style=flat" alt="issues" height="20"></a><br>
  <a href="https://paypal.me/seb5594"><img src="https://img.shields.io/static/v1?label=Support&amp;message=PayPal&amp;color=0070BA&amp;logo=paypal&amp;logoColor=white&amp;style=for-the-badge" alt="PayPal" height="24"></a>
  <a href="https://buymeacoffee.com/seb5594"><img src="https://raw.githubusercontent.com/seb5594/Home-Assistant-Apps/473dc258f963096745aac327df54950eb9b59066/.github/assets/support-beer.svg" alt="Buy me a beer" height="24"></a><br>
  <a href="https://github.com/seb5594/hass-tasso_lost_pet_watch-integration#license"><img src="https://img.shields.io/github/license/seb5594/hass-tasso_lost_pet_watch-integration?label=license&amp;style=flat" alt="license" height="20"></a>
</p>
<!-- header:end -->

![TASSO Lost Pet Watch logo](custom_components/lost_pet_watch/brand/logo@2x.png)

Find public missing-pet notices from **TASSO e.V.** near a chosen location. This independent
community integration is not affiliated with TASSO e.V. and does not access private owner data.

[Deutsch](README.de.md) · [Lost Pet Watch API](https://github.com/seb5594/aiotasso_lost-pet-watch-api)

> [!WARNING]
> **A personal message to anyone who believes black cats bring bad luck:**
>
> I created this project to help missing animals find their way home. Black cats deserve just as much love and protection as any other animal.
>
> If you even think about abusing this tool for fun, out of boredom, or because of superstition to hunt black cats or hurt them: Keep your damn hands off it! And may Satan haunt you in your sleep when you least expect it and make your life hell on earth!!!
>
> **Help these animals. They are scared enough already.**

## Installation

Add `https://github.com/seb5594/hass-tasso_lost_pet_watch-integration` as a
**custom integration repository** in HACS, download it and restart Home Assistant.
Then open **Settings → Devices & services → Add integration → TASSO Lost Pet Watch**.
HACS default-catalog submission is prepared in [`docs/marketplace.md`](docs/marketplace.md) and
will follow a public release and successful HACS and Hassfest checks.

The Home Assistant domain is `lost_pet_watch`. To migrate from the former
`hass-tasso_tierregister-integration` repository, first add this new repository in HACS and
download it while the old integration is still installed. Restart Home Assistant, add
**TASSO Lost Pet Watch** once and choose **Import an existing search**. Select each previous search
area to carry over its filters, notification settings, history, entity IDs and device identity.
The old search is removed only after the imported one starts successfully. Repeat the import for
each previous search area. After every old search is imported, remove the former repository from
HACS. Existing service, event, WebSocket and card names with the
`tasso_tierregister` prefix remain supported as compatibility aliases. If the old Lovelace card
was already registered in the current session, its folder stays in place until the next Home
Assistant restart so the active card URL continues to work. At the next startup, TASSO Lost Pet Watch
registers the old card URL itself and then removes the verified old integration folder.
Home Assistant releases without native flow menus show the same two choices in a compact
setup selector.

For manual installation, copy `custom_components/lost_pet_watch` to your config directory
and restart. The manifest installs the Python library from an immutable GitHub commit archive,
so GitHub must be reachable during installation. This repository contains the Home Assistant
integration and card; the [Lost Pet Watch API](https://github.com/seb5594/aiotasso_lost-pet-watch-api)
contains the website adapter. No account with TASSO e.V. or API token is needed.

Setup uses a short two-field form. Select a Home Assistant zone (Home is preselected) and a
search radius. The zone list shows a configured address or, when available, a resolved street,
postcode and locality beside each zone name. The zone supplies the search center coordinates.
A reverse lookup also attempts to fill the optional postcode/city filter; if that lookup is
unavailable, coordinates still work. Address lookups use OpenStreetMap's public
[Nominatim service](https://operations.osmfoundation.org/policies/nominatim/): zone
coordinates are sent to it, requests are cached and limited to one per second.
The form spends at most ten seconds enriching labels. If you have many zones or the service
is unavailable, remaining choices fall back to their zone names and coordinates.
Breed, color, identification and notification filters remain available in the integration
options. Add the integration again for another independent search area.
The resulting integration entry is titled with the selected zone's readable name and,
when reverse lookup succeeds, postcode and locality instead of raw coordinates.
Existing coordinate-only entry titles are updated on the next setup when their search
center still matches a Home Assistant zone.

## Search and entities

The default search uses your HA home coordinates, a 20 km radius, loss dates within the
last 90 days, all species, a real photo, and a six-hour update interval. Configure several
areas by adding more entries. Options allow 5–100 km in steps of five, date limit
(`0` means unlimited), species, breed, sex, color, identification flags, and a notify service.
Country and postcode/city are passed to TASSO e.V. together with the chosen center.

- **Matching pets sensor:** count and compact `reports` summaries for dashboard lists.
- **Latest pet sensor:** full public profile of the first notice in the result order,
  including loss information, photos, description, masked identification and poster link.
- **One sensor per missing pet:** state `missing`, public profile attributes, photo and
  official reporting links. This also covers regional notices without coordinates.
- **Map markers:** one per notice with actual coordinates published by TASSO e.V. Their state is distance
  from the HA home; `distance_km` is distance from the configured search center.
- **Latest pet image:** on HA 2023.7 and newer. Older versions still expose `entity_picture`
  on sensors and markers for picture cards.

Home Assistant groups the two overview sensors and latest-pet image under a **search area
device**. Each current missing pet has its own **child device** named with the animal and
SNR; its pet sensor and map marker, when one exists, belong to that device. The SNR is the
stable identity within a search area. A notice without coordinates still has a pet device
and sensor. When a notice leaves a complete search result, its entities and empty child
device are removed. A disappearing notice does not prove that the animal was found.

Regional results without coordinates remain in the list by default, with unknown distance
and no marker. Their radius cannot be independently verified. No coordinates are fabricated.
With a finite age limit, notices without a loss date are excluded. Dates are interpreted
as calendar dates in HA's configured timezone.

## Notifications and automations

The first successful search establishes a baseline without notifications. Enable
`notify_initial` only if you want notifications for every initial match. Later new SNRs
emit `lost_pet_watch_new_report` with `entry_id` and the full public profile. The previous
`tasso_tierregister_new_report` event is also emitted for existing automations.
Configure `notify_service` for one legacy target, `notify_services` for several comma-separated
targets, `notification_actions` for custom actions, or `persistent_notifications` for a Home
Assistant notification alone. Enabling any delivery target also creates a persistent Home
Assistant notification with public details and a photo when TASSO e.V. supplies one. Notify
targets receive a title, message, official notice URL and available image.

```yaml
alias: New missing pet nearby
trigger:
  - platform: event
    event_type: lost_pet_watch_new_report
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
| `lost_pet_watch.refresh` | `entry_id` | Refresh the selected area now |
| `lost_pet_watch.get_report` | `entry_id`, `snr` | Public notice details |
| `lost_pet_watch.validate_identifier` | `kind` (`transponder` or `tkn`), `identifier` | Local syntax only; never proof of registration |
| `lost_pet_watch.sighting_draft` | `snr`, `location_note` | Local draft and official notice link; nothing submitted |

Each action also remains available under the previous `tasso_tierregister` service domain.
Modern HA supports action responses. On older versions, and when no response is requested,
results emit `lost_pet_watch_action_result` and its previous alias
`tasso_tierregister_action_result`. Complete sightings on the official website. Latest-pet attributes, sighting drafts and
new-notice events also include `reporting_links` for TKN/transponder lookup, missing/found/
recovered animals and the hotline of TASSO e.V.

## Maintenance and compatibility

Home Assistant lists this integration under the **Pets** category.

This adapter reads HTML; there is no supported public search API from TASSO e.V. The site's robots.txt
excludes these paths. The project owner explicitly chose the read-only HTML adapter despite
that directive; this is not permission or endorsement from TASSO e.V. Keep polling conservative.
A search is limited to 100 pages by default; if that cannot cover the selected date window,
increase the budget or narrow the search. Incomplete scans are not silently accepted.

The [protocol analysis](https://github.com/seb5594/aiotasso_lost-pet-watch-api/blob/main/docs/protocol.md)
describes observed parameters, placeholders, pagination and error handling.
[Architecture](docs/architecture.md), [development and release](docs/development.md), and
[dashboard examples](docs/dashboards.md) explain the implementation.

The shared `seb5594/hass-workflows` engine supplies packaging, HACS validation and an
expanded compatibility matrix. This integration tests every stable HA release month in the
rolling five-year window, the latest stable and available previews. On `main`, it also tests
older releases month by month until it finds the first failing version, then records the
oldest verified passing minimum in `hacs.json`. Additional checks cover Ruff, mypy, ≥95%
runtime coverage and hassfest. Monthly targets broaden coverage, but do not mean every patch
release has been tested.

Diagnostics export only operational counts and limits. Public notice data and image links
appear in entity states and may therefore be retained by HA Recorder. For shorter retention,
exclude these entities from Recorder in your HA configuration. Removing a config entry
removes this integration's stored baseline; it does not delete Recorder history.

## Interactive dashboard card

**No manual Dashboard resource entry is required.** After the integration loads, Home
Assistant registers the included card as a frontend module. Reload an already open browser
tab after installing or upgrading. Add a card to any dashboard, search for
**TASSO Lost Pet Watch** in the card picker and use its visual editor, or paste this YAML:

```yaml
type: custom:lost-pet-watch-card
layout: horizontal
species:
  - cats
  - dogs
sort_by: distance
max_age_days: 30
max_distance_km: 25
```

The integration registers the card code; it does not add a card to your dashboards without
your choice. Existing dashboards using `custom:tasso-tierregister-card` continue to work. An
existing manually configured `/tasso-tierregister-card.js` resource can be
removed. Repeated script loads are harmless for installations that still have it. The
automatic module URL includes the integration version so an upgrade bypasses old browser
caches. It may not appear in the editable Lovelace **Resources** list because Home Assistant
loads it through the frontend module registry.

| Card option | Meaning | Default |
| --- | --- | --- |
| `title` | Optional heading above the results. Blank uses `TASSO Lost Pet Watch • Missing pets`; exactly one selected species changes this to `TASSO Lost Pet Watch • Missing cats`, `TASSO Lost Pet Watch • Missing dogs` or `TASSO Lost Pet Watch • Other missing pets`. | Automatic |
| `layout` | `horizontal` (side by side), `vertical` (stacked), or `featured` (one featured photo above the result grid) | `horizontal` |
| `species` | Select `cats`, `dogs` and/or `other`; the visual editor offers Cats, Dogs and Other. Existing public labels such as `Katze` and `Hund` remain supported. | All species |
| `sort_by` | `distance` (nearest first) or `loss_date` (newest loss date first) | `distance` |
| `max_age_days` | Maximum days since the reported **loss date**, not the publication date; `0` disables this card filter | `0` |
| `max_distance_km` | Maximum calculated distance from the configured search center; `0` disables this card filter | `0` |
| `show_empty` | Set to `false` to hide the card when no notices match its own filters. The editor preview and loading errors stay visible. | `true` |
| `show_direction` | Show a compass direction from the search center when TASSO e.V. provides coordinates | `true` |
| `show_location` | Show the public loss location on each result card | `true` |

The card combines reports from all configured search areas and sorts by distance by default.
Choose `loss_date` to put the newest loss date first; ties and notices without a loss date are
ordered by distance. Reports without coordinates follow those with known distances; a
positive distance limit hides them because their distance cannot be verified. The nearest
matching animal is highlighted. The **Featured + grid** layout puts the closest result in a
larger card above the remaining results. The old `triangle` value is still accepted as an
alias for `featured`; the redundant square choice was removed.
The card's filters affect only its display, not which notices the integration fetches.

Each result shows its public loss location and loss date from TASSO e.V. when available. It also shows
the compass direction from the selected search area's center to the published notice
coordinates, alongside the calculated distance. The direction is omitted when either
coordinate is unavailable. The detailed view includes the public profile fields the library
parses: species, breed, sex, color, birth date, loss date and location, special features,
identification hint, description, all available photos and the poster link. TASSO e.V. may publish
only a locality instead of a street; the card does not invent or look up a more precise address.

Click a pet photo to open a full-screen gallery. It loads all photos available in the TASSO e.V.
notice, shows the current photo number, and offers previous/next controls when there is more than
one image; left/right arrow keys and Escape also work. While additional photos are loading, a
status appears over the image; if loading fails, the gallery says so. The **Open TASSO e.V.
profile** button opens the official notice. The operating system may hand that HTTPS link to MeinTASSO when the app is
installed and configured to handle it; otherwise it opens in the browser. No app-specific deep
link for individual notices is documented. The separate **More details** button opens the
integration's detailed view immediately with the available search data, then adds the full public
profile and all available photos when they load. A loading or error message makes slow or failed
requests visible. The view includes the loss location, markings, official notice and hotline.
**Report a found animal** opens the official reporting page of
TASSO e.V. The `tel:` button calls the hotline on devices that support phone links. This
integration never submits a sighting itself.
TASSO e.V. may publish only a locality rather than a street address or named contact person;
the card displays the information available in the public notice.

When a genuinely new SNR arrives after the baseline, an open card shows a prominent
banner with the animal's primary photo and last public location. That live banner is not
replayed after a dashboard reload. Persistent notifications and the event described above
remain available independently of whether a dashboard is open. See
[dashboard examples](docs/dashboards.md) for a card alongside sensors and a map.

## Custom notification actions

In **Settings → Devices & services → TASSO Lost Pet Watch → Configure**, `notify_services`
accepts multiple services such as `notify.mobile_app_phone, notify.mobile_app_tablet`.
`notification_actions` uses Home Assistant's visual action selector on HA 2022.8 and newer.
On HA 2021.11 through 2022.4, enter the same action list as JSON. Each action names a
`domain.service` and can include `data` and `target`. For example:

```json
[{"action":"script.turn_on","data":{"entity_id":"script.pet_alert","variables":{"title":"{{ title }}","message":"{{ message }}"}}}]
```

The exact strings `{{ title }}` and `{{ message }}` are replaced recursively in action
data. They can be passed as script variables, as shown above, or used in a message sent to
another service. Choose a service that exists in your Home Assistant instance. The form
checks the action structure; a delivery failure is logged and does not interrupt searches.
Notification actions run for new reports after the initial baseline, unless you explicitly
enable initial notifications.

## If something does not appear

| Symptom | What to check |
| --- | --- |
| Card missing from the picker | Confirm the integration has a configured search area, restart HA after installing, then fully reload the browser tab. |
| `Custom element doesn't exist` | Update to the current release and reload the browser. Remove any outdated manually entered card resource; the module is now registered automatically. |
| No card results | Check the search area's entities and reduce card-only species, age or distance filters. A positive distance limit excludes notices without coordinates. |
| No new-report alert | The first scan is intentionally quiet. Check `notify_initial`, targets, action names and the HA log; existing SNRs are not announced again after restart. |
| Found-animal button opens a website | Reporting stays with TASSO e.V. No app-specific deep link is assumed. |

<!-- support:begin (generated, shared text) -->
## Say thanks ☕

I spend a lot of my free time building these projects because I genuinely enjoy turning new Home Assistant ideas into something useful and sharing them with the community. Many of the smart home gadgets I buy end up here sooner or later – preferably local and cloud-free! As much as I enjoy it, there is still a lot of time and work behind each project.

If you like one of my projects or it makes your everyday life a little easier, a GitHub star ⭐, feedback or a hot drink for my next sleepless night would mean a lot to me. Every bit of support keeps me motivated to bring more ideas to life!

[![PayPal](https://img.shields.io/static/v1?label=Support&message=PayPal&color=0070BA&logo=paypal&logoColor=white&style=for-the-badge)](https://paypal.me/seb5594) [![Buy me a beer](https://raw.githubusercontent.com/seb5594/Home-Assistant-Apps/473dc258f963096745aac327df54950eb9b59066/.github/assets/support-beer.svg)](https://buymeacoffee.com/seb5594)
<!-- support:end -->

<!-- license:begin (generated from the license file) -->
## License

[![license](https://img.shields.io/static/v1?label=license&message=MIT&color=5B6770&style=flat)](LICENSE)

Published under the [MIT License](LICENSE).
<!-- license:end -->
