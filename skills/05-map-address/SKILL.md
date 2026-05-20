---
name: map-address
description: >-
  Map source data fields to the Address (AD) entity — physical locations for each
  organization. Handles address normalization, deduplication, and the one-to-many
  expansion pattern. Use after mapping Client (Skill 02).
---

# Map to Address (AD) Entity

You are mapping source data to the **Address (AD)** entity. This is typically the **highest-volume entity** — organizations can have from 1 to 50,000+ addresses. Each address becomes a separate API call, and each produces a `DocumentId` that the Delivery Rules entity depends on.

**Scale matters here.** Address count drives the migration timeline. The formula is `5 + 2N` API calls per organization where N = addresses.

## Target Schema — Address (AD)

**FK:** `userId` = CL DocumentId (set by the migration engine)

| Field | Type | Required | Description |
|-------|------|:--------:|-------------|
| `addressType` | string | Yes | "invoice", "commercial", "residential" |
| `addressName` | string | No | Street address summary |
| `addressLabel` | string | Yes | Unique label (e.g., "BILLTO", sequence number) |
| `isValidated` | boolean | No | Postal service validation |
| `addressOverriden` | boolean | No | Manual override flag |
| `accountNumber` | number | Yes | FK to parent organization (numeric account ID) |
| `addressSequence` | number | Yes | Ordering sequence within account |
| `receiverName` | string | No | Contact at this address |
| `street` | string | Yes | Street address line 1 |
| `complement` | string | No | Suite, floor, building (line 2) |
| `city` | string | Yes | City |
| `state` | string | Yes | State/province code |
| `postalCode` | string | Yes | Postal/ZIP code |
| `neighborhood` | string | No | Neighborhood/county |
| `country` | string | Yes | Country code (default: "USA") |
| `geoCode` | number | No | Geocoding identifier |
| `poBox` | boolean | No | Is PO Box address |
| `dunsNumber` | number | No | DUNS business identifier |
| `isActive` | boolean | Yes | Active/inactive flag |
| `rdi` | string | No | Residential Delivery Indicator |
| `createDate` | string | No | Original creation date |

**Returns:** `DocumentId` — used as FK for Delivery Rules (DR).

## Mapping Instructions

### Key Questions

1. **Where do addresses live in the source?** Same table as the organization (embedded), separate table (normalized), or a mix?
2. **How are addresses keyed?** Composite key (account + sequence), standalone ID, or position-based?
3. **How many addresses per organization?** Get the distribution from Skill 00. This determines the migration timeline.
4. **Is there a billing address vs. shipping address distinction?** Map to `addressType`: billing → "invoice", shipping → "commercial".
5. **Are there inactive/deleted addresses?** Decide: migrate all, or only active.

### Common Transformations

| Pattern | Example |
|---------|---------|
| **Address type derivation** | Sequence 1 → "invoice" (billing), all others → "commercial" |
| **Label generation** | Billing → "BILLTO", others → sequence number as string |
| **Postal code truncation** | "10001-1234" → "10001" (5-digit) |
| **Address line split** | Source has one field → split into `street` + `complement` |
| **Address line join** | Source has 3 address lines → join into `street`, overflow to `complement` |
| **State normalization** | "New York" → "NY", "California" → "CA" |
| **Country normalization** | "United States" → "USA", "US" → "USA" |
| **Empty complement** | Source has no suite/floor → `complement: ""` |

### Deduplication Strategy

Source data often has duplicate addresses (same address, different sequence numbers). Decide:
- **Keep all** — preserve source system's structure exactly
- **Deduplicate** — merge by normalized address; keep the one with the lowest sequence
- **Mark duplicates** — load all but flag potential duplicates for review

## Output Template

```markdown
# Address (AD) Entity Mapping — [Customer Name]

## Address Source Structure
- Source location: [same table / separate table / API]
- Key: [account_id + sequence / standalone ID]
- Total addresses in source: [count]
- Active/inactive: [how determined]

## Address Distribution (from Skill 00)
| Range | Count | % |
|-------|------:|--:|

## Field Mapping

| # | Target Field | Required | Source Field | Transform | Notes |
|:-:|-------------|:--------:|-------------|-----------|-------|
| 1 | addressType | Yes | | | |
| 2 | addressName | No | | | |
| 3 | addressLabel | Yes | | | |
| 4 | isValidated | No | | | |
| 5 | accountNumber | Yes | | | |
| 6 | addressSequence | Yes | | | |
| 7 | receiverName | No | | | |
| 8 | street | Yes | | | |
| 9 | complement | No | | | |
| 10 | city | Yes | | | |
| 11 | state | Yes | | | |
| 12 | postalCode | Yes | | | |
| 13 | country | Yes | | | |
| 14 | geoCode | No | | | |
| 15 | poBox | No | | | |
| 16 | isActive | Yes | | | |
| 17 | rdi | No | | | |

## Deduplication Strategy
[Keep all / Deduplicate / Mark duplicates] — [rationale]

## Normalization Rules
1. Postal code: [rule]
2. State: [rule]
3. Country: [rule]

## Risks
1. [risk — e.g., accounts with 50K+ addresses will take hours each]
```

## Code Traceability — Reference Implementation

This skill's target schema is exactly what
`reference-implementation/adapters/vtex_adapter.py::create_address`
writes. Every field listed above is set in that one method.

| Target Field(s) | Notes |
|-----------------|-------|
| `addressName` | API-required (verified empirically). Toolkit uses `f"ADDR-{addressSequence}"` when source label is missing. |
| `userId` | FK to the parent CL `DocumentId`. Set by the engine before the adapter call. |
| `addressType` | `"commercial"` for B2B; addresses with `isBilling: true` get `"invoice"`. |
| `street`, `city`, `state`, `postalCode`, `country` | Direct pass-through; `country` defaults to `"USA"`. |
| `postalCode` | Truncated to 5 digits if a 9-digit ZIP is supplied. |
| `receiverName` | Recipient variety: drawn from a roster of synthetic names per address. |
| Boolean fields | `isActive`, `poBox`, etc. — normalized via `normalize_bool` helper. |

## Validation Checklist

- [ ] Address source structure is documented (embedded vs. separate table)
- [ ] All required fields (addressType, addressLabel, accountNumber, addressSequence, street, city, state, postalCode, country, isActive) have a mapping
- [ ] Address type derivation rule is defined (which addresses are "invoice" vs. "commercial")
- [ ] Label generation is deterministic and unique within an account
- [ ] Deduplication strategy is documented
- [ ] Address distribution is included (this drives the timeline projection)
