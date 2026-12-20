# Changelog

## Unreleased

- Add `show_empty: false` to hide a dashboard card when no notices match its own filters.
- Fix saving search options when species or sex is set to **All**, including clearing existing filters.
- Prefix the integration, search-area titles, notifications, card picker and default card headings
  consistently as **TASSO Lost Pet Watch**. Existing config-entry titles are normalized on setup.

## 2026.12.06.3

- **Integration domain renamed to `lost_pet_watch`.** Existing `tasso_tierregister` searches are imported
  on setup: each one becomes an entry of the new integration. Its entities keep their entity IDs, names,
  areas, labels and settings, and its history is copied over. If an import fails, the old search is
  restored. Afterwards the old `custom_components/tasso_tierregister` folder is removed.

## 2026.12.06.2

- Rebrand the integration and its card as **TASSO Lost Pet Watch** across Home Assistant, setup titles,
  notifications, documentation and default card headings. Existing technical IDs remain stable.
- Use a **TASSO Lost Pet Watch** identifier for reverse geocoding and point documentation to the renamed
  Home Assistant and API repositories.

## 2026.12.06.1

- Show a pet's available summary immediately when **Weitere Details** is opened, then enrich it with the full public profile and photos. Report loading failures in the detail view instead of appearing unresponsive.
- Keep all photos from both the search summary and the loaded profile in the gallery, and show photo-loading status so a single-image result can be distinguished from an unfinished request.
- Move the fullscreen photo title and counter below the mobile status area, and keep the close control and image away from system safe areas.

## 2026.12.06

- Add the Home Assistant `pets` integration category.
- Run compatibility checks against every stable Home Assistant release in the rolling five-year window and probe older releases to find the verified minimum.
- Sync the compatibility workflow with the current shared `hass-workflows` template.
- Open a full-screen photo gallery from each pet image, load all available TASSO e.V. photos, and show navigation and the image count when multiple photos exist.
- Move the official TASSO e.V. profile link to the clearly labeled **Steckbrief öffnen** button.

## 2026.12.05.3

- Replace the free-text species filter in the card editor with multi-select options for cats, dogs and other animals.
- Add distance and newest-loss-date sort orders, and generate a species-aware heading when the title is blank.
- Open the official TASSO e.V. notice when a pet photo or name is clicked; keep the in-card profile and photo gallery on a separate button.

## 2026.12.05.2

- Rename the Home Assistant and HACS integration display name to **TASSO e.V. Tierregister** in the manifest, translations, card picker and guides.

## 2026.12.05.1

- Use the full organization name, TASSO e.V., consistently in public-facing card actions, notifications, search-area titles, setup text and documentation.

## 2026.12.05

- Refresh the Lovelace card and visual editor with responsive, theme-aware styling, concise field guidance and explicit defaults.
- Show public loss locations, loss dates and calculated compass directions beside each pet. Direction is derived from coordinates published by TASSO e.V. and the matching configured search center.
- Rename the former triangle layout to "Featured + grid" / "Fokuskarte + Raster", remove the redundant square choice and retain legacy `triangle` YAML support.
- Expose the search-center coordinates only on the authenticated frontend report response to calculate direction consistently with distance.

## 2026.12.04.2

- Zone choices now show their configured address or a cached, rate-limited reverse-geocoded street, postcode and locality when available. Invalid coordinates and lookup failures keep the setup form usable.

## 2026.12.04.1

- The dashboard card loads automatically with the integration. A separate Lovelace resource entry is no longer needed.
- Loading the card uses a versioned module URL so browser caches receive updates, and repeated imports remain safe for installations with an existing manual resource.
- English and German README guides now cover card filters, layouts, reporting links, notifications, setup and troubleshooting.
- Each current notice is grouped as a child device of its search area, with a pet sensor and optional map marker. Config-entry titles now use the selected zone's name and resolved place.

## 0.1.0

- ✨ Initial version created from the integration template.
