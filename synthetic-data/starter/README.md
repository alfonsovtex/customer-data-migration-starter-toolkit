# Bundled sample synthetic data

This folder ships with **five pre-generated sample accounts** so
partners can run the importer immediately, without having to run the
generator first. The five accounts span the most common B2B
archetypes so a first-run load is visually demonstrative — not five
copies of the same shape.

| File | Archetype | Addresses | Departments | What it shows |
|------|-----------|----------:|:-----------:|----------------|
| `sample-SAMPLE000.json` | Single-location startup | 1 (billing only) | 0 | Minimum viable B2B account — single ship-to address |
| `sample-SAMPLE001.json` | Standard SMB | 3 (1 bill + 2 ship) | 2 | The "default" B2B shape |
| `sample-SAMPLE002.json` | Regional distributor | 8 (1 bill + 7 ship) | 3 | Geo-distributed shipping operations |
| `sample-SAMPLE003.json` | Multi-department enterprise | 5 (1 bill + 4 ship) | 5 | Larger Org Unit hierarchy with cost-center departments |
| `sample-SAMPLE004.json` | National account | 12 (1 bill + 11 ship) | 4 | High-volume, coast-to-coast distribution |

**Total footprint when loaded:** 5 parent OUs + ~14 child OUs + 5 CL
records + 29 AD records + 5 buyer users — small enough for any demo,
big enough to see the model scale.

## Try it

```bash
python3 scripts/customer_starter_importer.py \
  --env dev \
  --files synthetic-data/ \
  --child-org-units 2
```

> Note: the `departments` field in each JSON is metadata only. Actual
> child Org Unit count comes from `--child-org-units N` (default 2),
> so all five archetypes load the same hierarchy depth unless you
> change the flag.

## Generating your own data

For larger demos or load testing, generate fresh data:

```bash
# 10 accounts, all the same shape (3 addresses each)
python3 scripts/generate_starter_accounts.py \
  --count 10 --addresses 3 --departments 2 --prefix MYDEMO

# OR: regenerate the 5-archetype mix with a different prefix
python3 scripts/generate_starter_accounts.py \
  --archetype-mix --prefix MYDEMO

# OR: tier mix (3 small + 2 medium)
python3 scripts/generate_starter_accounts.py \
  --tier-mix --prefix MYDEMO
```

The generator writes new files to this folder. The `.gitignore`
preserves only `sample-*.json`, so your generated files are local-only
and don't pollute the repo.

## Why these are committed

Most generator outputs are gitignored to keep the repo clean. The
`sample-*.json` files are the exception — they're the "30-second
quickstart" payload that lets a partner who just cloned the repo
verify the chain works before they generate their own data.
