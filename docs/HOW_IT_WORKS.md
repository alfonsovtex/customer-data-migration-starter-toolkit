# How It Works -- Customer Data Migration Starter Toolkit

## Sequence diagram (per organization)

```
Toolkit                 VTEX
   |                      |
   |---POST CL----------->|
   |<--201 + DocumentId---|
   |                      |
   |---POST Org Unit----->|
   |<--200 + id-----------|
   |                      |
   |---POST scope-------->|
   |<--204----------------|
   |                      |
   |---POST AD #1-------->|
   |<--201 + DocumentId---|
   |                      |
   |---POST AD #2-------->|
   |<--201 + DocumentId---|
   |   ...                |
```

## Concurrency

The engine uses `asyncio.Semaphore(N)` where N is the `--concurrency`
flag (default: 10, max recommended: 20). Each task processes one
organization fully before releasing its slot.

```python
sem = asyncio.Semaphore(concurrency)

async def throttled(org):
    async with sem:
        return await import_single_organization(org)

results = await asyncio.gather(*(throttled(o) for o in orgs))
```

## Authentication

Every API call carries:

```
X-VTEX-API-AppKey:    vtexappkey-{account}-XXXXXX
X-VTEX-API-AppToken:  <token>
Content-Type:         application/json
Accept:               application/json
```

No JWT exchange, no cookies, no session state. The toolkit makes one
HTTP request per entity. Stateless, simple, repeatable.

## Retry / backoff

The adapter retries only on transient statuses: 408, 409, 429.

```
attempt 1: immediate
attempt 2: 1s + jitter (0.5-3.0s)
attempt 3: 2s + jitter
attempt 4: 4s + jitter
attempt 5: 8s + jitter
attempt 6 (final): 16s + jitter, capped at 30s
```

After 5 retries, the step is recorded as failed and the engine moves
on to the next address (or next organization). The full failure detail
goes to the JSON report.

**The toolkit does NOT retry on 4xx errors other than the three above.**
A 400 means the data is bad -- fixing it via retry just wastes API calls.

## Idempotency

A re-run is NOT idempotent because every CL POST creates a new
DocumentId, even if the email matches an existing record. To make a
re-run safe:

1. Use `--test-prefix` to keep a known prefix (e.g., `99` -- the default)
2. Run the cleanup script before re-running

```bash
# Cleanup first
python3 scripts/cleanup_starter_load.py --env dev \
  --report reports/<previous_load>.json --yes

# Then re-run
python3 scripts/customer_starter_importer.py --env dev --files synthetic-data/
```

## Report structure

`reports/starter_load_<env>_<ts>.json` looks like:

```json
{
  "env": "dev",
  "host": "https://mystore.myvtex.com",
  "mode": "starter (basic, no schema setup)",
  "generated": "20260519_182900",
  "organizations": [
    {
      "source_id": "80014001",
      "target_id": "9980014001",
      "success": true,
      "total_time_ms": 3149,
      "created_ids": {
        "CL": "9f8980b2-...",
        "B2B-ORG": "93026e36-...",
        "AD-1": "d62ca5ac-...",
        "AD-2": "8869c0d0-...",
        "AD-3": "f4f06159-...",
        "AD-4": "9b6f28c7-...",
        "AD-5": "e5e86bc2-..."
      },
      "steps": [/* one entry per API call with status, time_ms, retries */],
      "failed_messages": []
    }
  ]
}
```

The companion CSV has one row per organization with the same headline
data plus a verify URL into the VTEX Admin.

## Performance characteristics

Measured on a live VTEX stage account, 2026-05-19:

| Step | Latency |
|------|---------|
| CL POST | 600-900 ms |
| Org Unit POST | 200-300 ms |
| Contract Scope POST | 200-300 ms |
| AD POST | 300-400 ms |

For a 5-address organization that's ~3 seconds end-to-end. At
concurrency 10, throughput is ~150-200 organizations/min for small
accounts.
