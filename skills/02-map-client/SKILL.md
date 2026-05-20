---
name: map-client
description: >-
  Map source data fields to the Client (CL) entity — the root organization
  record. Produces a field-by-field mapping with transformations and gap
  analysis. Use after completing Skill 00 (source analysis).
---

# Map to Client (CL) Entity

You are mapping source data to the **Client (CL)** entity — the root
record that represents an organization / company / account in VTEX
Master Data v1. Every other entity depends on this one. The `CL` POST
returns a `DocumentId` (GUID) that becomes the foreign key for the
Address (`AD`) records (`AD.userId`) and the Org Unit's `contractIds`
scope.

## Target Schema — canonical Client (CL) subset

The starter toolkit writes only the canonical B2B subset. Vanilla VTEX
MD v1 enforces only `email` as required, but for a useful B2B record
the toolkit always sets the fields below. See
[`docs/DATA_MODEL.md`](../../docs/DATA_MODEL.md) for empirical
evidence and field tiers.

| Field | Type | API-required | Why |
|-------|------|:------------:|-----|
| `email` | string | Yes | Unique identifier. Can be synthetic (e.g. `{accountId}@yourdomain.com`). |
| `firstName` | string | No | Used by the Admin's customer-name column. |
| `lastName` | string | No | Used by the Admin's customer-name column. |
| `isCorporate` | boolean | No | `true` for B2B orgs; the Buyer Portal reads this to show org-related panels. |
| `corporateName` | string | No | Legal/registered name shown in contracts management. |
| `tradeName` | string | No | Display/trade name. |
| `corporateDocument` | string | No | External account ID — the primary lookup key. |
| `document` | string | No | Same value as `corporateDocument`; some VTEX apps look this up instead. |
| `documentType` | string | No | E.g., `"accountNumber"`. |
| `approved` | boolean | No | `true` so the buyer can log in via storefront. |
| `businessPhone` | string | No | Primary B2B contact phone. |
| `isNewsletterOptIn` | boolean | No | Marketing consent. Default `false`. |
| `vtex.payments.paymentSystemIds` | array<string> | No | Allowed payment method IDs. Empty array if none. |
| `vtex.catalog.collectionIds` | array<string> | No | Allowed catalog collections. Empty array if none. |
| `vtex.checkout.creditCards` | array<string> | No | Pre-tokenized credit cards. Empty array. |

**Returns:** `DocumentId` (GUID) — used as the FK for `AD` (`userId`
field) and the Org Unit's `contractIds` scope.

## Mapping Instructions

For each target field, find the corresponding source field and define
the transformation.

### Decision Framework Per Field

Ask these questions for each target field:

1. **Does a source field exist?** → Map it directly or with transformation.
2. **No source field, but can be derived?** → Document the derivation logic.
3. **No source field, not derivable?** → Use the recommended default.
4. **Source field exists but format differs?** → Define the transformation.

### Common Transformations

| Pattern | Example |
|---------|---------|
| **Company name split** | Source: `"ACME CORPORATION"` → `firstName: "ACME"`, `lastName: "CORPORATION"` |
| **Synthetic email** | No email in source → `email: "{accountId}@your-test-domain.com"` |
| **Boolean normalization** | `"Y"` → `true`, `"N"` → `false`, `null` → `false` |
| **Document duplication** | `corporateDocument` and `document` get the same value |
| **Payment restriction** | Source payment codes → mapped to platform payment system IDs |

## Output Template

```markdown
# Client (CL) Entity Mapping — [Customer Name]

## Field Mapping

| # | Target Field | API-required | Source Field | Transform | Confidence | Notes |
|:-:|-------------|:------------:|-------------|-----------|:----------:|-------|
| 1 | email | Yes | | | | |
| 2 | firstName | No | | | | |
| 3 | lastName | No | | | | |
| 4 | isCorporate | No | | | | |
| 5 | corporateName | No | | | | |
| 6 | tradeName | No | | | | |
| 7 | corporateDocument | No | | | | |
| 8 | document | No | | | | |
| 9 | documentType | No | | | | |
| 10 | approved | No | | | | |
| 11 | businessPhone | No | | | | |
| 12 | isNewsletterOptIn | No | | | | |
| 13 | paymentSystemIds | No | | | | |

## Gaps (target fields with no source)
| Target Field | Proposed Default | Risk |
|-------------|:----------------:|:----:|

## Unmapped Source Fields (source fields with no target)
| Source Field | Type | Decision: Ignore / Custom Field / Archive |
|-------------|------|-------------------------------------------|

## Transformation Functions Needed
1. [function name]: [input] → [output] — [description]

## Risks & Questions for Architect
1. [risk or decision needed]
```

## Code Traceability — Reference Implementation

This skill's target schema is exactly what
`reference-implementation/adapters/vtex_adapter.py::create_client`
writes. Every field listed above is set in that one method. If you
need to extend the payload (e.g. add custom-MD fields for an
account-specific schema), copy the toolkit and add to that method.

| Target Field | Where it's set |
|--------------|----------------|
| `email` | `create_client` — `f"{test_id}@poc-test.com"` |
| `firstName`, `lastName` | direct pass-through from source data |
| `isCorporate` | hardcoded `True` (toolkit always loads B2B orgs) |
| `corporateName`, `tradeName` | direct pass-through |
| `corporateDocument`, `document` | both set to the prefixed `test_id` |
| `documentType` | defaults to `"accountNumber"` |
| `approved` | hardcoded `True` |
| `businessPhone` | direct pass-through (falls back to `homePhone` if absent) |
| `isNewsletterOptIn` | hardcoded `False` |
| `vtex.{payments,catalog,checkout}` | scope object; `paymentSystemIds` filled from input, others empty |
