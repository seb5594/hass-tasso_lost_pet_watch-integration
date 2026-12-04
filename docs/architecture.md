# Four layers

| Layer | Location | Boundary |
| --- | --- | --- |
| Domain | `domain/` | Validated search profile; gateway and history protocols |
| Application | `application/` | Complete refresh, enrichment, baseline, new-notice detection |
| Infrastructure | `infrastructure/` | HA Store, version adapters, optional delivery |
| Presentation/composition | HA-required root modules | Config flow, coordinator, entities, actions, diagnostics, setup |

Home Assistant discovers platform modules at the component root. Those thin adapters
compose the inner layers; domain and application import no Home Assistant modules.
The presentation layer also maps each search area to a parent device and each current
notice to a child device keyed by search-area entry and SNR. A per-pet sensor ensures that
notices without coordinates have a device; a map marker joins it when coordinates exist.
Removal after complete scans cleans up empty notice devices.
The separate library owns HTTP, HTML and website-specific validation. Its public facade
is injected into the search monitor through `Gateway`. Storage uses a separate protocol.

The monitor loads a profile-specific baseline, retrieves a complete snapshot, enriches new
notices and the first displayed notice, and persists identifiers before returning a state.
Any failure before that commit leaves the baseline unchanged. The coordinator translates
errors into HA update failures; entity removal runs only on successful complete updates.
Notifications happen after persistence so routine reloads do not replay the whole search.
A crash between persistence and delivery can lose a notification; this is documented rather
than presented as exactly-once delivery.

Version differences stay at `infrastructure/compat.py` and the service response adapter.
Before 2023.7, `image` is an upload component, not an entity platform. Old config entries
forward platforms individually; newer entries use batch forwarding. New HA coordinators
receive their config entry. Both legacy `hass.data` and modern `runtime_data` are populated.

## Gemini handoff reconciliation

The shared Gemini work and the supplied “TASSO API-Bibliothek für Home Assistant” PDF
provided the initial requirements. The implementation retains the package/domain names,
session ownership, six-hour default, photo/location filters, persistent SNR baseline,
map/image entities, complete public profiles and manual reporting helpers.

The handoff explicitly marked its selectors, dog code and pagination as unverified. Those
were replaced with observed website behavior and anonymized live fixtures. Its proposed
7–8-digit TKN constraint was corrected to the observed local website rule (digits, at most
eight characters, value above 40000). No handoff code or unpack script was executed.
The user's later choices govern the 90-day default, inclusion of regional non-mappable
notices, four-layer split, and the documented robots.txt override. A runtime “verified”
switch is unnecessary for a fixed, tested adapter; structural changes instead raise errors.
