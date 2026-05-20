# Architecture -- Customer Data Migration Starter Toolkit

## Goal

Make a partner or SI productive on VTEX B2B customer migration in
under 5 minutes, on a vanilla VTEX account, with no schema setup and
no proprietary client-specific code.

## Entity model (basic mode)

```
Organization (Client / CL)
├── B2B Organization Unit
│   └── Contract Scope (link CL <-> Org Unit)
└── Address(es) [1..N]
```

Four entity types. All standard. None require custom Master Data
schema. None require any VTEX app to be installed beyond what ships in
a fresh account.

## Dependency chain

```
1. POST CL                    -> returns DocumentId (userId)
2. POST Org Unit              -> uses tradeName from CL; returns orgUnitId
3. POST Contract Scope        -> POST {ids: [userId]} to /scopes/contractIds
4. For each address:
   POST AD                    -> uses userId; returns AD DocumentId
```

There is no shortcut. Each step depends on the ID returned by the
previous one. The migration engine handles this chaining automatically.

## Execution model

```
                Migration Engine
                       |
  +--------------------+--------------------+
  |                    |                    |
  Org A                Org B                Org C
  |                    |                    |
  Sequential           Sequential           Sequential
  (CL -> Org Unit ->   (CL -> Org Unit ->   (CL -> Org Unit ->
   Scope -> AD x N)    Scope -> AD x N)     Scope -> AD x N)

   <-- Parallel across organizations: 10-20 concurrent -->
```

- **Sequential within an organization** because each entity needs the
  previous DocumentId.
- **Parallel across organizations** because organizations are independent.
- **Concurrency cap of ~20** because beyond that, VTEX APIs start
  returning 429s with diminishing returns.

## Why this design

| Decision | Rationale |
|----------|-----------|
| 4 standard entities only | Works on every VTEX account, no schema setup |
| AppKey + AppToken auth | Standard, programmatic, no JWT exchange complexity |
| Test prefix on IDs | Makes test data identifiable and cleanup safe |
| Per-org sequential, cross-org parallel | The only correct concurrency pattern given the dependency chain |
| Reports persist DocumentIds | Cleanup is a one-line invocation later |

## What the engine does NOT do (intentional)

- Does not validate the source data against a schema -- bring valid data
- Does not retry on 4xx errors -- those are data problems, fix them upstream
- Does not delete on failure -- partial loads can be inspected and resumed
- Does not push to multiple accounts simultaneously -- one env per run

## How to extend

If your customer's data needs custom fields:

- Add the custom MD entity in the VTEX admin first
- **Reach out for the extended toolkit** (which has full AR + DR +
  customFieldSettings support)
- The starter toolkit's data files are forward-compatible — the
  extended toolkit reads them as-is and just adds extra POST calls.

## Starter scope vs. extended scope

| Capability | Starter (this toolkit) | Extended (reach out) |
|------------|:----------------------:|:--------------------:|
| CL (customer profile) | YES | YES |
| AD (address) | YES | YES |
| B2B Org Unit + Scope | YES | YES |
| AR (account rules, custom MD) | -- | YES |
| DR (delivery rules, custom MD) | -- | YES |
| customFieldSettings (custom MD) | -- | YES |
| Schema setup needed | NO | YES |
| Time to first run | 5 min | 30-60 min |
| Suitable for | partner demos, SI on-ramp | enterprise migration |
