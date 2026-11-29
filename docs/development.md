# Development and release

Clone this repository, `aiotasso_tierregister` and `hass-workflows`. Build the library wheel
with `python -m build --wheel`. From this repository:

```sh
UV_FIND_LINKS=../aiotasso_tierregister/dist \
  python ../hass-workflows/.scripts/ha_matrix.py run --live
```

The engine installs the manifest's exact requirement. `UV_FIND_LINKS` supplies the unpublished
local wheel during development, without altering production requirements or bypassing dependency
resolution. After publishing, omit it. For a specific version use the engine's frozen target
or one of its curated release numbers. Tests use offline gateway doubles and genuine HA;
they never query live TASSO pages. Pure baseline tests also run inside that harness.

`ruff check custom_components .github/ha_tests` and `ruff format --check` enforce formatting.
Run mypy in the 2024.6.4 HA environment. The additional quality workflow reuses the engine to
prepare that environment and requires at least 95% branch-inclusive coverage of runtime code.
On minimal hosts without Python development headers, use `UV_MANAGED_PYTHON=1` so uv
selects complete Python installations when compiling historical HA dependencies.

The shared compatibility workflow separately discovers stable and preview versions and the
five-year support window. Old fixture packages can emit their own deprecation warnings.

## Publishing order

1. Merge the `hass-workflows` tag-only release opt-in for this repository.
2. Configure the library's PyPI Trusted Publisher, review and publish `aiotasso-tierregister==0.1.0`.
3. Verify a clean install from PyPI, then merge and rerun this repository's checks.
4. Tag `v0.1.0`; the shared engine builds the HACS ZIP and GitHub release.
5. Test HACS custom-repository installation. Default-catalog submission is a separate,
   manually triggered workflow and review.

Do not tag the integration before its pinned Python dependency exists. The shared engine's
main-branch release path is intentionally disabled for this project by the tag-only opt-in.
The integration source remains Apache-2.0 and the separate library MIT.
