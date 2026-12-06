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

1. Publish the Python library to PyPI through its Trusted Publisher and verify a clean install.
   The integration can then move from the immutable GitHub archive requirement to the published
   `lost-pet-watch-api` version before its stable release.
2. Merge the integration and create its next public stable release after HACS Action and Hassfest
   pass. Run **Marketplace catalog** validation on that exact release commit as well.
3. In GitHub Actions, dispatch **Marketplace catalog** on the default branch for that release commit
   with `submit` disabled first. Review the `marketplace-submission` artifact and confirm it targets
   `seb5594/hass-tasso_lost_pet_watch-integration`.
4. Submit the `tasso_tierregister` brand assets to `home-assistant/brands` as a separate PR.
5. Configure the `CATALOG_SUBMISSION_TOKEN` repository secret with the repository owner's classic
   GitHub token and `public_repo` scope. The token must be able to create a public fork and PR in
   `hacs/default`.
6. Dispatch **Marketplace catalog** again with `submit` and `publishing_docs_read` enabled. The
   workflow verifies the stable release and successful validation run on its commit before opening
   the catalog PR.

Official guidance: [HACS integration requirements](https://hacs.dev/docs/publish/integration/),
[default-catalog submission](https://hacs.dev/docs/publish/include/), and
[PyPI Trusted Publishers](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).
