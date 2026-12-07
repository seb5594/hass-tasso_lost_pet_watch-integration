# Dashboard examples

Replace entity IDs with those from your configured search area.

```yaml
type: vertical-stack
cards:
  - type: entity
    entity: sensor.tasso_50_100_8_700_matching_pets
  - type: picture-entity
    entity: sensor.tasso_50_100_8_700_latest_pet
  - type: map
    geo_location_sources:
      - tasso_tierregister
    default_zoom: 11
  - type: markdown
    content: >-
      {% for pet in state_attr('sensor.tasso_50_100_8_700_matching_pets', 'reports') or [] %}
      - [{{ pet.name }} ({{ pet.snr }})]({{ pet.url }}) —
      {{ (pet.distance_km | round(1) | string) + ' km' if pet.distance_km is not none else 'distance unknown' }}
      {% endfor %}
```

The map shows only real coordinates and combines all configured search areas from TASSO e.V.
The list also includes regional notices without coordinates. A notice disappearing from
the search is not proof that the animal has been found; it may have aged out or been removed.
For full details, open the official notice link or inspect the latest-pet sensor attributes.
Each notice also has a pet sensor under its own child device; a map marker joins that device
only when TASSO e.V. publishes coordinates. The two overview sensors belong to the search-area
parent device.

## Interactive missing-pet card

The integration registers `/lost-pet-watch-card.js` automatically as a versioned
frontend module when the first search area loads. Refresh an open browser tab after
installing or upgrading, then choose **TASSO Lost Pet Watch** in the card picker. A manual
Dashboard resource entry is unnecessary. The card uses Home Assistant's authenticated
connection and updates when notices refresh.

```yaml
type: custom:lost-pet-watch-card
layout: featured # horizontal, vertical, featured
species:
  - cats
  - dogs
sort_by: distance # or loss_date
max_age_days: 30
max_distance_km: 25
```

The first card is the nearest notice with a known distance. The `featured` layout gives the
nearest result a larger image above the result grid. Existing `triangle` values continue to
work as an alias; `square` is no longer offered because it duplicates the side-by-side layout.
Regional notices with unknown
distance follow. Choose `sort_by: loss_date` to show the newest loss dates first; notices with
equal or unknown dates then follow the distance order. Click a photo to open the full-screen
gallery. It loads all photos available to the integration, shows the current image count and
offers previous/next buttons when multiple photos exist. A status message makes lazy photo
loading or a failure visible. **Open TASSO e.V. profile** opens the official missing notice.
**More details** opens immediately with the data already available and adds the full public profile
and photos when they load. The status shows a loading or error message while more information is
requested. The operating system may open MeinTASSO for that HTTPS link when its
app-link handling is enabled; otherwise the notice opens in a browser. No app-specific deep link
for individual notices is documented. The reporting button opens the official
found-animal page of TASSO e.V., and the hotline button calls
+49 6190 937300 on devices that support `tel:` links. The TASSO e.V. page handles the
sighting report. The integration does not submit a sighting automatically.

Each pet card shows the public loss location and date, plus its compass direction from the
matching search center when both sets of coordinates are available. The details view shows
the public fields from TASSO e.V. parsed by the library, including markings, description, images and
poster link. A street address appears only when TASSO e.V. provides it.

The refreshed visual card editor uses theme-aware fields and short descriptions for title,
layout, species, sort order, age, distance and display options. Its species dropdown offers
Katzen/Cats, Hunde/Dogs and Andere/Other, with multiple choices. Leave the title blank for an
automatic heading: `TASSO Lost Pet Watch • Missing pets`, or `TASSO Lost Pet Watch • Missing cats`, `TASSO Lost Pet Watch • Missing dogs` or
`TASSO Lost Pet Watch • Other missing pets` when exactly one species is selected. German Home Assistant
uses the corresponding `Vermisste Tiere`, `Vermisste Katzen`, `Vermisste Hunde` and `Vermisste Sonstige`
headings. Age means days since the public loss date, not the notice publication date. A new-report banner appears for notices
that arrive after the initial search. Its photo is included when available. It is a live
banner, so it is not replayed after a dashboard reload.
