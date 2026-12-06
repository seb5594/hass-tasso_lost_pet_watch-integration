# Development and release

Clone this repository, `aiotasso_lost-pet-watch-api` and `hass-workflows`. Build the library wheel
with `python -m build --wheel`. From this repository:

```sh
UV_FIND_LINKS=../aiotasso_lost-pet-watch-api/dist \
  python ../hass-workflows/.scripts/ha_matrix.py run --live
```

The engine installs the manifest's exact requirement. `UV_FIND_LINKS` supplies the unpublished
local wheel during development, without altering production requirements or bypassing dependency
resolution. After publishing, omit it. For a specific version use the engine's frozen target
or one of its curated release numbers. Tests use offline gateway doubles and genuine HA;
they never query live TASSO e.V. pages. Pure baseline tests also run inside that harness.

`ruff check custom_components .github/ha_tests` and `ruff format --check` enforce formatting.
Run mypy in the 2024.6.4 HA environment. The additional quality workflow reuses the engine to
prepare that environment and requires at least 95% branch-inclusive coverage of runtime code.
On minimal hosts without Python development headers, use `UV_MANAGED_PYTHON=1` so uv
selects complete Python installations when compiling historical HA dependencies.

The shared compatibility workflow tests every stable release month in the rolling five-year
window, plus the latest stable release and published previews. `.github/ha-compatibility.json`
enables that full monthly matrix and a backward probe that tests older releases month by month
until the first failure. On the default branch, the tested boundary can lower the HACS minimum
to the oldest passing Home Assistant release. Old fixture packages can emit their own
deprecation warnings.

## Publishing order for PyPI and HACS

The PyPI distribution is `lost-pet-watch-api`; its source repository is
`seb5594/aiotasso_lost-pet-watch-api`. Set up its PyPI Trusted Publisher for owner `seb5594`,
workflow `publish.yml` and environment `pypi`, then publish the version documented in the
library release guide. Verify a clean PyPI install before changing this integration's manifest
from the immutable API GitHub archive to the exact published package version.

The integration release `2026.12.06.2` already exists. After PyPI publication, update its manifest
to the verified package pin and set the next build to `2026.12.06.3`. Merge only after the
manifest requirement installs cleanly and the HACS Action, Hassfest and Home Assistant checks pass.
The shared `hass-workflows` engine automatically creates the GitHub release and HACS ZIP from the
default branch after those checks pass; do not create the tag or release manually.

Then follow [`docs/marketplace.md`](marketplace.md): run the marketplace workflow on the PR before
merging and on the exact release commit after publication, submit the missing brand entry to
`home-assistant/brands`, and finally dispatch the guarded HACS catalog submission. The integration
source remains Apache-2.0 and the separate library MIT.


## Configuration-flow installation fix (0.1.1)

The original PyPI requirement could not be installed: the package registry returns 404.
Previously, local matrix tests used a prebuilt wheel, hiding that release dependency failure.
The manifest now uses the immutable library commit
`1593f9ffd5544b1f2b6d2128ac4e583246fa51f6` as a PEP 508 GitHub archive requirement.
A clean environment successfully installed that exact requirement without a local wheel.
Return to a PyPI version pin after a published distribution has been verified.

Tests now cover the actual authenticated configuration HTTP endpoint and JSON serialization,
not only direct flow-manager calls. Service schema tests assert invalid input is rejected
before gateway calls. Numeric options reject non-finite values, booleans and fractional
integers; the maximum loss age is 36,500 days. Boolean settings require actual booleans.
These checks cover identified boundary classes, not every theoretically possible input.

The project-specific `check_installation.py` runs through the shared engine before
packaging, including releases. It downloads manifest requirements without a local cache
or preinstalled wheel, so an unavailable dependency fails the release check.

Validation for this fix: all 54 runtime tests pass on HA 2021.11.5, 2024.6.4,
2026.11.3 and 2026.12.0b2, installing the declared GitHub archive without a local
wheel override. Coverage on HA 2024.6.4 is 98.26% including branches. Hassfest,
Ruff, mypy and the shared engine validation pass. The HTTP regression also
checks rejected NaN inputs: older HA versions otherwise return HTTP 500 when
non-finite defaults are serialized back into the form.

## Date-based releases

Use `YYYY.MM.DD` for the first release of a day and append `.1`, `.2`, etc.
for subsequent builds. Do not append `.0`. Update the manifest version and
push the matching date tag without a `v` prefix to trigger the shared release workflow.
