# HACS Marketplace submission

Repository: [`seb5594/hass-tasso_lost_pet_watch-integration`](https://github.com/seb5594/hass-tasso_lost_pet_watch-integration)

## Prepared in this repository

- `hacs.json` identifies the integration as **Lost Pet Watch** and enables release ZIPs.
- The repository is a public GitHub integration repository with one integration under
  `custom_components/tasso_tierregister/`.
- `.github/workflows/marketplace-catalog.yml` runs the HACS Action and Home Assistant Hassfest,
  then prepares a catalog PR artifact. A guarded submit option can open the PR after release.
- The README provides a HACS custom-repository installation link.

The Home Assistant domain and release ZIP filename remain `tasso_tierregister` so existing
installations and their registered entities continue to work. HACS shows the display name
**Lost Pet Watch**.

## Requirements before catalog submission

HACS requires a public repository that can be installed as a custom repository, passing HACS
Action and Hassfest workflows, and a full GitHub release created after those checks pass. The
default catalog is maintained in [`hacs/default`](https://github.com/hacs/default). Its checks
also validate the integration manifest and Home Assistant brand entry. The public brand catalog
currently has no `tasso_tierregister` entry. Submit the integration PNG assets from
`custom_components/tasso_tierregister/brand/` to
[`home-assistant/brands`](https://github.com/home-assistant/brands) under
`custom_integrations/tasso_tierregister/` before the catalog PR is reviewed. Home Assistant
brand entries accept PNG variants only; the original SVG source is kept at
`assets/lost-pet-watch-icon-source.svg`.

## Submission steps for the next stable release

The current integration release is `2026.12.06.2`. The next build on this date is
`2026.12.06.3`. The Home Assistant release engine publishes a GitHub release and ZIP automatically
from the default branch after its required checks pass. The HACS catalog should target the next
release, after a successful HACS Action and Hassfest run.

1. Publish the Python library to PyPI through its Trusted Publisher and verify a clean install.
2. Update the integration manifest to pin the exact PyPI package version and set the next
   integration version to `2026.12.06.3`. Keep the immutable GitHub archive pin until the PyPI
   version installs successfully.
3. Before merging that integration change, dispatch **Marketplace catalog** on its PR branch with
   `submit` disabled. Confirm HACS Action and Hassfest pass. Merge the PR after the required checks
   pass; the shared release engine will create the stable GitHub release and HACS ZIP.
4. Dispatch **Marketplace catalog** on the exact release commit with `submit` disabled. Review the
   `marketplace-submission` artifact and verify it targets
   `seb5594/hass-tasso_lost_pet_watch-integration`.
5. Submit the `tasso_tierregister` PNG brand assets to `home-assistant/brands` as a separate PR.
6. Configure the `CATALOG_SUBMISSION_TOKEN` repository secret with the repository owner's classic
   GitHub token and `public_repo` scope. The token must be able to create a public fork and PR in
   `hacs/default`.
7. Dispatch **Marketplace catalog** again on the default branch with `submit` and
   `publishing_docs_read` enabled. The workflow verifies the stable release and successful
   validation run on its commit before opening the catalog PR.

Official guidance: [HACS integration requirements](https://hacs.dev/docs/publish/integration/),
[default-catalog submission](https://hacs.dev/docs/publish/include/), and
[PyPI Trusted Publishers](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).
