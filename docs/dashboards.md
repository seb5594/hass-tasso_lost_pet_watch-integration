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
