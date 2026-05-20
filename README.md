# VTEX Customer Data Migration -- Starter Toolkit

**Author:** Alfonso Suarez ([@alfonsosuarez](https://github.com/alfonsosuarez))

A 100% out-of-the-box loader for B2B customer organizations into a
vanilla VTEX account. **Zero schema setup. Just configure your
AppKey/AppToken and run.**

Built from real production work migrating hundreds of thousands of
enterprise B2B accounts. This toolkit packages the *standard-only*
subset for partners and SIs to use as a fast on-ramp.

> Need custom Master Data fields, Account Rules, Delivery Rules, or other
> extended B2B patterns? **Reach out for the extended toolkit** — it
> builds directly on this one.

---

## What it does (per organization)

```
1. POST /api/dataentities/CL/documents              CL  - customer profile
2. POST /api/organization-units/v1                  Org Unit
3. POST /api/organization-units/v1/{id}/scopes/...  link Org Unit -> CL
4. POST /api/dataentities/AD/documents  (x N)       N addresses
```

That is it. Four standard, public, documented VTEX endpoints. No
custom Master Data entities, no custom fields, no schema setup.

For an organization with 5 addresses, that's **8 API calls** total
and ~3 seconds end-to-end (verified on a live VTEX stage account
2026-05-19).

---

## Quick Start (5 minutes, see [`QUICKSTART.md`](QUICKSTART.md) for the full version)

```bash
# 1. Install
pip install -r requirements.txt

# 2. Configure credentials
cp env.example.json env.json
# edit env.json: set account_name, app_key, app_token

# 3. Run the importer on the BUNDLED sample data (no generator step needed)
python3 scripts/customer_starter_importer.py \
  --env dev \
  --files synthetic-data/ \
  --child-org-units 2

# 4. Verify in the VTEX Admin
#    https://{account}.myvtex.com/admin/contracts-management
```

The toolkit ships with three pre-generated `sample-*.json` files in
`synthetic-data/starter/` so the partner's first run works without
needing to invoke the generator. To make your own data later:

```bash
python3 scripts/generate_starter_accounts.py --count 5 --addresses 3
```

A successful run looks like:

```
  Customer Data Migration Starter Toolkit
  ============================================================
  Environment:    dev (mystore)
  Host:           https://mystore.myvtex.com
  App Key:        vtexappkey-mystore-XXXXXX
  Files to load:  5
  Concurrency:    10
  Test prefix:    99
  Mode:           STARTER -- basic, no schema setup needed
                  Loads CL + Org Unit + Scope + AD
                  Skips AR, DR, customFieldSettings

  Results
  -------
    [OK  ]  src=80014001  tgt=9980014001  cl=a3b9... org=12cd... addr=5  3.1s
    [OK  ]  src=80014002  tgt=9980014002  cl=b4c0... org=22de... addr=5  3.0s
    [OK  ]  src=80014003  tgt=9980014003  cl=c5d1... org=32ef... addr=5  3.2s
    [OK  ]  src=80014004  tgt=9980014004  cl=d6e2... org=42f0... addr=5  3.1s
    [OK  ]  src=80014005  tgt=9980014005  cl=e7f3... org=5301... addr=5  3.0s

  Organizations: 5/5 succeeded (0 failed)
  Addresses:     25
  Wall time:     3.4s
```

---

## What you get

```
customer-data-migration-starter-toolkit/
├── README.md                       <- you are here
├── env.json                        <- credentials (DO NOT COMMIT real keys)
├── apispec/                        <- bundled VTEX OpenAPI specs
│   ├── masterdata-api.json
│   ├── organization-units-api.json
│   └── manifest.json
├── cursor-commands/                <- /slash commands for Cursor and Claude
│   ├── load-accounts.md
│   ├── generate-accounts.md
│   ├── cleanup-load.md
│   └── update-specs.md
├── docs/
│   ├── ARCHITECTURE.md             <- entity model, dependency chain
│   ├── DATA_MODEL.md               <- CL + AD field reference
│   └── HOW_IT_WORKS.md             <- API call flow, concurrency
├── examples/
│   └── sample_account_payload.json <- minimal CL + 1 AD example
├── reference-implementation/
│   ├── migration_engine.py         <- platform-agnostic orchestrator
│   └── adapters/
│       └── vtex_adapter.py         <- VTEX API calls
├── scripts/
│   ├── customer_starter_importer.py
│   ├── generate_starter_accounts.py
│   ├── cleanup_starter_load.py
│   └── update_api_specs.py
├── skills/                         <- AI skills to guide the workflow
│   ├── 00-analyze-source-data/
│   ├── 02-map-client/
│   ├── 04-map-organization-unit/
│   ├── 05-map-address/
│   ├── 09-generate-synthetic-data/
│   └── 11-run-migration/
├── reports/                        <- output (auto-created)
└── synthetic-data/                 <- generated test data (auto-created)
```

---

## Authentication and permissions

The toolkit uses VTEX **AppKey + AppToken** authentication on every
request. Get them from:

```
VTEX Admin -> Account Settings -> Application Keys -> Create app key
```

The AppKey needs two roles granted:

| Role | Why |
|------|-----|
| **Master Data admin** (or any role that allows write to CL + AD entities) | To POST CL and AD documents |
| **Organization Units admin** | To POST `/api/organization-units/v1` and its scopes |

Without the second role, you'll get a 403 on the Org Unit step but the
CL + AD writes will succeed. (Use `--skip-b2b` if you only want CL/AD.)

Configure in `env.json`:

```json
{
  "account_name": "mystore",
  "environments": {
    "dev": {
      "host": "https://{{account_name}}.myvtex.com",
      "app_key": "vtexappkey-{{account_name}}-XXXXXX",
      "app_token": "..."
    }
  }
}
```

The `{{account_name}}` placeholder is substituted at runtime so you can
swap accounts without editing every key string.

---

## Test prefix and idempotency

Every account written by the toolkit gets its `corporateDocument` and
related ID fields prefixed (default: `99`). So source ID `80014001`
becomes target ID `9980014001` on the VTEX side. This:

- Keeps test data clearly identifiable (every record starts with `99`)
- Makes cleanup safe -- the cleanup script only touches IDs from a known report
- Avoids collisions with real data on shared accounts

You can change the prefix with `--test-prefix`. For production migrations,
pass `--test-prefix ""` (empty) to load with the original IDs.

---

## Reports

After every run, the toolkit writes two reports to `./reports/`:

- `starter_load_<env>_<timestamp>.json` -- full step-by-step API call
  detail per organization (status codes, latency, retries, document IDs)
- `starter_load_<env>_<timestamp>.csv` -- one row per organization with
  CL DocumentId, Org Unit ID, address count, and a verify URL into the
  VTEX Admin

Hand the CSV to the customer or the integration team to verify each
record visually in the admin.

---

## AI skills (Cursor / Claude / any AI)

The `skills/` folder contains structured AI prompts for each step:

| Skill | When to use |
|-------|-------------|
| 00. Analyze source data | First step -- build a data dictionary from the customer's raw data |
| 02. Map client | Source fields -> CL entity |
| 04. Map organization unit | Source fields -> Org Unit name + contract scope |
| 05. Map address | Source addresses -> AD entity |
| 09. Generate synthetic data | Build mock test files |
| 11. Run migration | Execute the load with monitoring |

In Cursor, drop the skills into `.cursor/skills/`. In Claude or any
other AI, paste the contents of a `SKILL.md` into a fresh thread.

---

## Cleanup

Every loaded record is reversible:

```bash
python3 scripts/cleanup_starter_load.py \
  --env dev \
  --report reports/starter_load_dev_<timestamp>.json
```

Deletes ADs first, then the Org Unit (which auto-cleans the contract
scope), then the CL. Asks for explicit `yes` confirmation unless you
pass `--yes`.

---

## What this toolkit does NOT cover (and why)

The starter is intentionally narrow. We've explicitly *chosen* to leave
some things out so the toolkit can run on a vanilla VTEX account in
under 10 minutes without any platform setup. Each gap below has a
clearly stated reason and a "use this instead" pointer.

### Custom Master Data entities

| Need | Why we don't ship it | Where to find it |
|------|---|---|
| Account Rules (boolean flags, sourcing, permissions) | Requires custom MD entity (`AR`) with a schema definition | Reach out for the extended toolkit |
| Delivery Rules per address (sourcing, ship-complete) | Requires custom MD entity (`DR`) with a schema definition | Reach out for the extended toolkit |
| Custom fields on org units (PO #, cost center, …) | Requires custom MD entity `customFieldSettings` with a schema | Reach out for the extended toolkit |
| Account-level boolean flags (back-order, alt sourcing, …) | Same — these are per-customer policy fields stored as a custom MD entity | Reach out for the extended toolkit |

### Things that *can* be standard but need platform pre-setup

| Need | Why we don't auto-create | Where to find it |
|------|---|---|
| Pickup Points / "Locations" | Pickup points are tied to logistics topology (warehouses, polygons, opening hours). Synthesizing them would feel real but wouldn't actually let buyers pick anything up because the inventory side is missing. | [skill `20-bind-pickup-points`](skills/20-bind-pickup-points/SKILL.md) — bring your own pickup-point IDs, the skill wires them to the orgs |
| Product Collections per org | An empty collection is useless; SKU population is catalog setup. Better to bind real collections than create empty placeholders. | [skill `21-bind-collections`](skills/21-bind-collections/SKILL.md) — bring your own collection IDs, the skill scopes them to each org |
| Trade policies / price tables | Only meaningful when SKUs and pricing rules already exist on the account; creating these synthetically gives no buyer-facing effect. | The starter's importer accepts `--demo-price-tables 1,2` to demonstrate the binding API, but the IDs have to be valid policy IDs on the target account |
| Buyer login users (with passwords) | We DO create one buyer user per org by default and attach it to the parent OU (verified May 19, 2026). They have **no password** though — partner has to use **Admin → Impersonate** to demo, or trigger the OTP flow manually. Disable with `--no-create-buyer-users`. | [`docs/USERS_AND_IDENTITY.md`](docs/USERS_AND_IDENTITY.md) walks through the canonical create-and-attach chain |

### Things outside the toolkit's scope

| Need | Why it's not here |
|------|---|
| Punchout integration | Separate punchout emulator + cXML mappings — outside the customer-data-migration scope |

### What the starter delivers, summarized

```
CL  ───▶  Org Unit  ───▶  Org Unit Scopes  ───▶  Children OUs (departments)
                            │
                            ├── contractIds  ──▶  CL DocumentId
                            ├── addresses    ──▶  AD DocumentIds
                            ├── priceTables  ──▶  (opt-in placeholder)
                            └── paymentSystemIds (opt-in placeholder)

AD (× 3)  ──▶  1 Billing + 2 Shipping, with named recipients
                  ("Receiving Dock", "Mailroom", "Front Desk")

Buyer User ──▶  1 storefront login per org, attached to parent OU
                (no password — use Admin → Impersonate to demo;
                 disable with --no-create-buyer-users)
```

That's the **body** of B2B customer data. The extended toolkit (reach
out if you need it), the binding skills, and the platform apps above
extend it with permissions, financial controls, locations, catalog
scoping, and approval workflows.

---

## Performance reference

Real numbers from a live VTEX stage account smoke test (1 small
account, 1 address):

| Step | Latency |
|------|--------:|
| CL POST | 795ms |
| Org Unit POST | 240ms |
| Contract Scope POST | 272ms |
| AD POST x 5 | 342-408ms each |
| **End-to-end** | **3.15s** |

For larger loads, the original benchmark (160 accounts, 9,250
addresses, 18,980 records) ran in 3.6 minutes at 20 concurrency, with
zero errors and zero rate limiting. The starter toolkit uses the same
engine -- just with the AR/DR/custom-field steps skipped. Sub-tier
throughput should be 10-15% faster than the full toolkit.

---

## Updating the toolkit

VTEX evolves its APIs. Keep the bundled specs current:

```bash
python3 scripts/update_api_specs.py
```

Hashes the freshly-downloaded specs and writes a manifest. Compare
git-diff on `apispec/manifest.json` to detect breaking changes.

---

## Attribution

Built and maintained by Alfonso Suarez ([@alfonsosuarez](https://github.com/alfonsosuarez))
based on production work for a large enterprise B2B migration. The
toolkit is intentionally generic — no client-specific identifiers, no
proprietary terms, no internal naming conventions. Safe to fork, clone,
share with partners, or use as the basis for your own SI playbook.

If you ship something on top of this toolkit, a credit link back to
this repo would be appreciated but is not required.
