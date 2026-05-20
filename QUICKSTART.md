# Quickstart -- 5 minutes to your first load

This is the fastest path from `git clone` to "I can see synthetic
B2B organizations in the VTEX Admin." Everything else (architecture,
data model, custom mapping skills) is in [`README.md`](README.md) and
[`docs/`](docs/).

## Step 1 -- Install (~30s)

```bash
git clone <your-fork-url> customer-data-migration-starter-toolkit
cd customer-data-migration-starter-toolkit
pip install -r requirements.txt
```

Requires Python 3.10+. The only runtime dependency is `aiohttp`.

## Step 2 -- Configure credentials (~2 min)

```bash
cp env.example.json env.json
```

Open `env.json` and fill in your VTEX account name + AppKey + AppToken
in either the `dev` or `stage` block (or both). Get them from
**VTEX Admin → Account Settings → Application Keys**.

The AppKey needs these admin roles:
- **Master Data** — to write CL and AD records
- **Organization Units** — to create OUs and bind scopes
- **VTEX-Id** — to create buyer login users (default ON; can be disabled)

`env.json` is `.gitignore`d. Don't commit it.

## Step 3 -- First load with bundled sample data (~30s)

The toolkit ships with a small synthetic dataset (3 organizations) so
you can run the full chain immediately:

```bash
python3 scripts/customer_starter_importer.py \
  --env dev \
  --files synthetic-data/ \
  --child-org-units 2
```

Expected output:

```
  Mode:           STARTER -- basic, no schema setup needed
                  Loads CL + Org Unit + Scopes + AD
                  Child Org Units / parent: 2
                  Attach address scope:     True
                  Create buyer users:       True
                  Skips AR, DR, customFieldSettings (custom MD)

  3 organizations loaded (3 ok) in ~12s
  API calls: ~39 | Retries: 0 | Concurrency: 5

  Reports:
    reports/starter_load_dev_<timestamp>.json
    reports/starter_load_dev_<timestamp>.csv

  Verify in the VTEX Admin:
    https://<your-account>.myvtex.com/admin/contracts-management
```

## Step 4 -- Verify (~30s)

Open the link printed at the bottom of the run. You should see 3 new
contracts with status **Active**, each linked to a parent Org Unit
that has 2 child departments and 3 addresses (1 billing + 2 shipping).

For the buyer-user demo:
- **Admin → Customers → Customer profiles**
- Search for `buyer-` in the email column
- Click any synthetic buyer → **Impersonate** to see the storefront
  context that buyer would have

## Step 5 -- Clean up (~30s)

When you're done exploring, reverse the load:

```bash
python3 scripts/cleanup_starter_load.py \
  --env dev \
  --report reports/starter_load_dev_<timestamp>.json \
  --yes
```

This deletes ADs, child OUs, parent OUs, the CL, and detaches the
buyer user from the OU. (The underlying VTEX-Id user record persists;
see [`docs/USERS_AND_IDENTITY.md`](docs/USERS_AND_IDENTITY.md) for why.)

## Step 6 -- Generate fresh data (optional, ~10s)

To make a new dataset of your own size:

```bash
python3 scripts/generate_starter_accounts.py \
  --count 10 --addresses 3 --departments 2 \
  --prefix DEMO
```

The generator writes to `synthetic-data/starter/` and prints the
count + paths. Run the importer again with `--files synthetic-data/`
to load them.

## What's next

- Read [`README.md`](README.md) for the complete picture (what we do,
  what we don't, why)
- Read [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) to map your own
  source data into the toolkit's CL / Org Unit / AD shape
- Read [`docs/USERS_AND_IDENTITY.md`](docs/USERS_AND_IDENTITY.md) for
  the authoritative VTEX B2B user-identity guide
- Browse [`skills/`](skills/) -- AI skills for Cursor/Claude that
  guide a partner through mapping their own customer data
- For Pickup Points and Catalog Collections, see the Group B skills
  (`skills/20-bind-pickup-points/` and `skills/21-bind-collections/`)
- For custom Master Data entities (AR, DR, customFieldSettings),
  **reach out for the extended toolkit**
