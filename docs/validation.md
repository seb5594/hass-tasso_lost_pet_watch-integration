# Local validation record

Executed with genuine Home Assistant packages through `hass-workflows/.scripts/ha_matrix.py`.
All 22 discovered/curated targets below passed the two layout tests and 24 integration tests.
The final search-area options regression was additionally rerun on 2021.11.5, 2024.6.4,
2026.11.3 and 2026.12.0b2. Intermediate patch versions were not individually executed.

| Home Assistant | Python | Result |
| --- | --- | --- |
| 2021.11.5 | 3.9 | Passed |
| 2021.12.10 | 3.9 | Passed |
| 2022.4.7 | 3.9 | Passed |
| 2022.8.7 | 3.9 | Passed |
| 2022.12.8 | 3.9 | Passed |
| 2023.1.7 | 3.9 | Passed |
| 2023.2.5 | 3.10 | Passed |
| 2023.3.6 | 3.10 | Passed |
| 2023.6.0 | 3.10 | Passed |
| 2023.6.3 | 3.10 | Passed |
| 2023.7.3 | 3.10 | Passed |
| 2023.12.3 | 3.11 | Passed |
| 2024.3.3 | 3.11 | Passed |
| 2024.6.4 | 3.12 | Passed |
| 2024.7.4 | 3.12 | Passed |
| 2024.11.3 | 3.12 | Passed |
| 2025.1.4 | 3.12 | Passed |
| 2025.12.4 | 3.13 | Passed |
| 2026.2.3 | 3.13 | Passed |
| 2026.9.4 | 3.14 | Passed |
| 2026.11.3 | 3.14 | Passed |
| 2026.12.0b2 | 3.14 | Passed |

The library requirement was supplied as a locally built 0.1.0 wheel using `UV_FIND_LINKS`.
Historical HA dependencies remained pinned to their target releases. Python 3.13 targets
used uv-managed Python because the host installation lacked headers for lru-dict.
The large matrix ran in batches to stay within the workspace's inode capacity.

Additional checks:

- Integration: 98.51% branch-inclusive runtime coverage, 24 tests, HA 2024.6.4.
- Library: 51 tests on Python 3.9/3.12/3.14; 97.7–97.8% runtime coverage.
- Old dependency boundary: aiohttp 3.7.4.post0 and BeautifulSoup 4.9.3 on Python 3.9.
- Ruff lint/format and mypy for both repositories.
- Full hassfest validation from Core 2026.11.3: one integration, zero invalid integrations.
- Shared engine metadata, translation and HACS ZIP packaging checks.
- Shared-engine change: 33 release tests and 30 managed-template tests.
- Library wheel/sdist builds and twine metadata validation.

All tests use offline responses. Public website investigation established the protocol and
captured anonymized fixtures; it is not part of CI. This record is local validation, not a
claim that GitHub Actions or HACS marketplace review have completed.

The Python package was absent from PyPI at validation time. Publish it before expecting
normal dependency installation or the unmodified shared compatibility workflow to pass
without the development wheel. No release or PyPI upload was performed.
