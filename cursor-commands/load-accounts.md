# /load-accounts

Load buyer organization accounts into a VTEX account using the starter
toolkit (basic mode -- no custom Master Data schema needed).

## What it does

Calls the four standard VTEX endpoints in dependency order for each
account:

1. `POST /api/dataentities/CL/documents` -- create the customer profile
2. `POST /api/organization-units/v1` -- create the B2B Organization Unit
3. `POST /api/organization-units/v1/{orgUnitId}/scopes/contractIds` -- link
4. `POST /api/dataentities/AD/documents` -- one POST per address

No AR (Account Rules) or DR (Delivery Rules) are touched -- those are
custom Master Data entities and require schema setup. If you need them,
**reach out for the extended toolkit**.

## Prereqs

1. Edit `env.json` and fill in:
   - `account_name` -- your VTEX account
   - `app_key` and `app_token` for one or more environments

2. The AppKey needs two roles granted in VTEX Admin (Account Settings
   -> Roles):
   - **Master Data admin** (or equivalent for CL + AD entities)
   - **Organization Units admin** (legacy B2B endpoints)

3. Have synthetic JSON files ready:
   ```bash
   python3 scripts/generate_starter_accounts.py --count 5 --addresses 5
   ```
   Produces `synthetic-data/starter/*.json`

## How to invoke

```bash
# Basic load
python3 scripts/customer_starter_importer.py \
  --env dev \
  --files synthetic-data/

# Higher concurrency (max recommended: 20)
python3 scripts/customer_starter_importer.py \
  --env dev \
  --files synthetic-data/ \
  --concurrency 15

# Custom test prefix (default: 99)
python3 scripts/customer_starter_importer.py \
  --env dev \
  --files synthetic-data/small/ \
  --test-prefix 88
```

## Reports

Reports go to `./reports/`:

- `starter_load_<env>_<timestamp>.json` -- full step-by-step detail
- `starter_load_<env>_<timestamp>.csv` -- one row per organization with
  CL DocumentId, Org Unit ID, address count, and a verify URL into the
  VTEX Admin

## After loading

Verify in the admin:

```
https://{account}.myvtex.com/admin/contracts-management
```

You'll see the loaded organizations as Active contracts with their
Org Units and Addresses populated.

## Cleanup

```bash
python3 scripts/cleanup_starter_load.py --env dev \
  --report reports/starter_load_dev_<timestamp>.json
```
