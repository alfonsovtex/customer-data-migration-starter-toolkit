# Changelog

All notable changes to the VTEX Customer Data Migration Starter Toolkit.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) /
[Semantic Versioning](https://semver.org/).

## [0.3.0] -- 2026-05-19

### Added -- "Tier A" enrichments + buyer users + packaging

- **Buyer login users (default ON)**: Each loaded organization gets one
  storefront user via
  `POST /api/authenticator/storefront/users` and is attached to the
  parent OU via `POST /api/vtexid/organization-units/{ouId}/users`.
  The user has no password — partners use **Admin → Impersonate**
  to demo. Disable with `--no-create-buyer-users`. Verified end-to-end
  on a live VTEX stage account.
- **Child Org Units (departments)**: Each parent OU now gets 2-3 child
  OUs (e.g. "ACME - Sales", "ACME - Operations") demonstrating the
  hierarchy. Configure with `--child-org-units N`.
- **Address scope binding**: AD documentIds are bound to the parent
  Org Unit's `addresses` scope so they're navigable from the OU page.
- **Recipient variety**: Each org now generates 1 billing + 2 shipping
  addresses with named recipients (`Skylar Thompson (Accounts Payable)`,
  `Morgan Evans (Receiving Dock)`, `Sam Garcia (Shipping & Receiving)`)
  instead of all-shipping with the company name.
- **Optional demo scopes**: `--demo-price-tables` and
  `--demo-payment-systems` flags create `priceTables` and
  `paymentSystemIds` scopes on each parent OU as placeholders.
- **Group B skills**: New `skills/20-bind-pickup-points/` and
  `skills/21-bind-collections/` for the post-load steps that need
  platform pre-setup.
- **Authoritative user-identity guide**: `docs/USERS_AND_IDENTITY.md`
  with the full canonical create-and-attach flow, role assignment
  options, cleanup limitations, and Impersonate workflow.
- **Bundled sample data**: Three pre-generated `sample-*.json` files
  in `synthetic-data/starter/` so partners can run the importer
  immediately after cloning.
- **Packaging files**: `requirements.txt`, `.gitignore`, `LICENSE`
  (MIT, attributed to @alfonsosuarez), `env.example.json`,
  `QUICKSTART.md`, this `CHANGELOG.md`.

### Changed

- **OpenAPI spec source**: `update_api_specs.py` now pulls from
  `github.com/vtex/openapi-schemas` (master branch) as the canonical
  source, with the dev portal as fallback. Result: 8 specs in
  `apispec/`, all noticeably more complete than the dev-portal
  rendering.
- **Skills index reorganized**: Group A (no platform setup) vs
  Group B (requires platform pre-setup), so partners know what they
  need before running each one.
- **README "What we don't do"** section now categorizes gaps into
  three groups: custom MD entities, things needing platform pre-setup,
  things needing a separate VTEX app.
- **Cleanup**: `cleanup_starter_load.py` now detaches buyer users
  from OUs before deleting, and handles child OUs with
  `cascade=true`.

### Specs added to `apispec/`

The toolkit operates on the modern Buyer Portal scope-based model
exclusively. Only specs that the toolkit or its skills directly
exercise are bundled.

| File | Endpoints | Why |
|------|----------:|-----|
| `vtexid-api.json` | 14 | Storefront user creation + OU attach |
| `logistics-api.json` | 46 | Pickup Points (binding skill) |
| `catalog-api.json` | 133 | Collections (binding skill) |
| `buying-policies-api.json` | 5 | Trade policies / payment configuration |

### Fixed

- Empty `addressNumber` no longer crashes the generator on prefixes
  containing letters (e.g. `--prefix 8009TIERA`); the `accountNumber`
  field now extracts only digits from the source ID.
- `move_org_unit` now sanitizes `&` → `and` and `/` → `-` in OU names
  to satisfy the API's `InvalidOrganizationUnitName` validator.
- Documented that
  `POST /api//vtexid/organization-units/{ouId}/users` (the literal
  spec URL) has a double-slash typo; the working URL is the
  single-slash variant. The toolkit uses the correct URL.

### Removed

- Earlier prototype toolkit folders (and their zips) under
  `analysis/vtex-day-artifacts/`. Consolidated into this starter
  toolkit; the extended (custom-MD) variant is available on request.
- `apispec/storefront-roles-api.json` and `apispec/license-manager-api.json`
  — the toolkit operates on the modern Buyer Portal scope model only,
  so role-app endpoints are out of scope and shouldn't be implied as
  part of the supported flow.

## [0.2.0] -- 2026-05-18

### Added

- Initial public starter toolkit: CL + Org Unit + AD load with
  scopes, AI skills (Group A only), reference VTEX adapter, and
  the migration engine with retries / concurrency / structured
  reports.
- `docs/ARCHITECTURE.md`, `docs/DATA_MODEL.md`, `docs/HOW_IT_WORKS.md`.
- Cursor-commands for the four most common workflows.
