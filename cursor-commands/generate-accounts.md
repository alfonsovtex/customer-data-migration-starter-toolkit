# /generate-accounts

Generate synthetic buyer-organization JSON files for the starter toolkit.

## What it does

Generates realistic mock B2B customer organization data using:

- US city/state/postal combinations
- Diverse company names (prefix + suffix + random letters)
- Multiple addresses per organization
- Standard MD V1 CL fields (no AR/DR/custom)

Each account file is shaped exactly like what the importer expects:
a JSON array containing one `Master Data CL` record and one `address`
record with all addresses inline.

## Usage

```bash
# Default: 5 small accounts, 5 addresses each
python3 scripts/generate_starter_accounts.py

# Specific count + addresses per account
python3 scripts/generate_starter_accounts.py --count 10 --addresses 8

# Tier mix: 3 small (5 addr) + 2 medium (15 addr)
python3 scripts/generate_starter_accounts.py --tier-mix

# Custom output directory
python3 scripts/generate_starter_accounts.py --output-dir ./test-data
```

## Output structure

```
synthetic-data/
  starter/                     <- when not using --tier-mix
    80014001.json
    80014002.json
    ...
  small/                       <- when using --tier-mix
    80014001.json
    80014002.json
  medium/
    80014101.json
    80014102.json
```

Account IDs are time-based (e.g., `80014001`) so each run produces a
fresh, non-colliding set. The importer adds a configurable prefix
(default: `99`) so the actual VTEX records get IDs like `9980014001`.

## Privacy note

The generator uses synthetic data only -- no real customer information
is ever embedded. Safe to commit, share, or redistribute.

## Next step

```bash
python3 scripts/customer_starter_importer.py \
  --env dev \
  --files synthetic-data/
```
