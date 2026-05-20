# /update-specs

Refresh the toolkit's bundled OpenAPI specs from the live VTEX
developer portal.

## What it does

Downloads fresh copies of:

- `masterdata-api.json` -- VTEX Master Data v1 (CL + AD endpoints)
- `organization-units-api.json` -- legacy B2B Organization Units

Writes them to `apispec/` and updates `apispec/manifest.json` with
SHA-256 hashes, endpoint counts, version numbers, and timestamps. Lets
you tell instantly whether VTEX has changed an API the toolkit depends
on.

## When to run it

- Before a major partner demo, to make sure the toolkit is on the
  latest spec
- Before a release of the toolkit, to capture a known-good baseline
- Whenever you suspect an API has changed (404s, new fields appearing
  in responses, deprecation warnings)
- As part of a periodic toolkit health check (e.g. monthly)

## Usage

```bash
python3 scripts/update_api_specs.py
```

Output looks like:

```
  Updating API specs in: apispec/

  [OK  ]  masterdata-api.json             58,432 B  (changed)
  [OK  ]  organization-units-api.json     12,118 B  (same)

  Manifest written: apispec/manifest.json

  Summary:
    masterdata-api.json: 8 endpoints, 12 schemas, v1.39.0
    organization-units-api.json: 5 endpoints, 7 schemas, v1.10.4
```

## Diff workflow

The manifest tracks every spec by SHA-256. To see what's changed since
the last run, compare the `apispec/manifest.json` git diff:

```bash
git diff apispec/manifest.json
```

If a hash changed, open the relevant spec file and review the diff.

## Audit checklist when a spec changes

For each changed file:

1. Check the `info.version` for a major bump (breaking changes
   convention)
2. Diff the `paths` keys -- new endpoints? deprecated endpoints?
3. Diff request/response schemas for endpoints the toolkit calls:
   - `POST /api/dataentities/CL/documents`
   - `POST /api/dataentities/AD/documents`
   - `POST /api/organization-units/v1`
   - `POST /api/organization-units/v1/{id}/scopes/contractIds`
4. If any of those changed, update `reference-implementation/adapters/vtex_adapter.py`

## Toolkit doesn't auto-apply spec changes

Specs are descriptive, not executed. Use them as a reference.
