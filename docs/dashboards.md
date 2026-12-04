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

The map shows only real coordinates and combines all configured TASSO search areas.
The list also includes regional notices without coordinates. A notice disappearing from
the search is not proof that the animal has been found; it may have aged out or been removed.
For full details, open the official notice link or inspect the latest-pet sensor attributes.

## Interactive missing-pet card

Add `/tasso-tierregister-card.js` as a JavaScript module in Dashboard resources, then add
this custom card to a dashboard. Home Assistant serves it after the first search area loads.
The card uses Home Assistant's authenticated connection and updates when notices refresh.

```yaml
type: custom:tasso-tierregister-card
title: Missing pets near me
layout: horizontal # horizontal, vertical, triangle, square
species:
  - Katze
  - Hund
max_age_days: 30
max_distance_km: 25
```

The first card is the nearest notice with a known distance. Regional notices with unknown
distance follow. Select an image to load the full public profile and photo gallery. The
reporting button opens TASSO's official found-animal page, and the hotline button calls
+49 6190 937300 on devices that support `tel:` links. TASSO's own page handles the
sighting report. The integration does not submit a sighting automatically.

The visual card editor exposes title, layout, species, age and distance filters. Species
values match the public TASSO text such as `Katze` and `Hund`. A new-report banner appears
for notices that arrive after the initial search. Its photo is included when available.
