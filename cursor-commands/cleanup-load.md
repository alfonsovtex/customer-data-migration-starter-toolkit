# /cleanup-load

Roll back a starter-toolkit load. Reads a report from a previous run and
deletes the records it created in reverse-dependency order.

## What it does

For each organization in the report:

1. DELETE every Address (AD) DocumentId
2. DELETE the B2B Organization Unit (cleans up the contract scope automatically)
3. DELETE the Client (CL) DocumentId

Reverse-dependency order is critical -- if you delete CL before AD,
the AD records may be orphaned (depending on the platform constraints).

## Prereqs

- A report file from a previous load: `reports/starter_load_<env>_<ts>.json`
- The same `env.json` configuration used for the load
- The same AppKey permissions used for the load (Master Data + Organization Units)

## Usage

```bash
# Interactive (asks for 'yes' confirmation)
python3 scripts/cleanup_starter_load.py \
  --env dev \
  --report reports/starter_load_dev_20260519_182900.json

# Non-interactive (CI / scripts)
python3 scripts/cleanup_starter_load.py \
  --env dev \
  --report reports/starter_load_dev_20260519_182900.json \
  --yes
```

## What gets deleted

Only the records created by the matching load. Other records on the
same account (real customers, other tests, etc.) are untouched.

## Safety

VTEX Master Data deletes are immediate and not soft-delete. There is no
"undo". Always:

- Run on dev/stage first
- Verify the report file matches what you expect to delete
- Keep a backup of the report before cleanup
