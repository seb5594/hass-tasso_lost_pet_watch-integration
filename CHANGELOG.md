# Changelog

## Unreleased

## 2026.12.04.2

- Zone choices now show their configured address or a cached, rate-limited reverse-geocoded street, postcode and locality when available. Invalid coordinates and lookup failures keep the setup form usable.

## 2026.12.04.1

- The dashboard card loads automatically with the integration. A separate Lovelace resource entry is no longer needed.
- Loading the card uses a versioned module URL so browser caches receive updates, and repeated imports remain safe for installations with an existing manual resource.
- English and German README guides now cover card filters, layouts, reporting links, notifications, setup and troubleshooting.
- Each current notice is grouped as a child device of its search area, with a pet sensor and optional map marker. Config-entry titles now use the selected zone's name and resolved place.

## 0.1.0

- ✨ Initial version created from the integration template.
