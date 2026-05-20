---
name: map-organization-unit
description: >-
  Map source data to the Organization Unit (B2B) entity — hierarchy nodes, contract
  scopes, and organizational structure. Use after mapping Client (Skill 02). This
  entity defines the B2B buying hierarchy.
---

# Map to Organization Unit (B2B) Entity

You are mapping source data to the **Organization Unit** — the B2B hierarchy that defines how buyers are organized, what contracts they operate under, and what custom fields (PO Number, Cost Center, etc.) are available at checkout.

This entity has three sub-operations that must be created in sequence after the Client (CL).

## Target Schema

### 4a. Organization Unit

| Field | Type | Required | Description |
|-------|------|:--------:|-------------|
| `name` | string | Yes | Organization unit name (e.g., "ACME Corp Org Unit") |

**Returns:** `orgUnitId`

### 4b. Contract Scope

| Field | Type | Required | Description |
|-------|------|:--------:|-------------|
| `ids` | array[string] | Yes | Array containing the CL DocumentId |

**Posted to:** `/organization-units/{orgUnitId}/scopes/contractIds`

### 4c. Custom Fields

| Field | Type | Required | Description |
|-------|------|:--------:|-------------|
| `id` | string | Yes | CL DocumentId |
| `customFields` | array[object] | Yes | Custom field definitions |

**Standard custom field structure:**

| Name | Enabled | Required | Level | Type |
|------|:-------:|:--------:|-------|------|
| PO Number | true | false | order | option |
| Cost Center | true | false | order | option |
| Release | true | false | order | option |
| Location | true | false | order | option |

## Mapping Instructions

### Key Questions

1. **Does the source system have organizational hierarchy?** (parent-child accounts, divisions, departments) → Map to org unit names.
2. **Does the source system have contract or agreement concepts?** → Map to contract scope.
3. **Does the source system have order-level fields customers fill in at checkout?** (PO numbers, cost centers, project codes) → Map to custom fields.
4. **Is the hierarchy flat or nested?** If flat (one level), create one org unit per account. If nested, determine how deep the tree goes.

### Common Patterns

| Pattern | Mapping |
|---------|---------|
| **Flat (no hierarchy)** | One org unit per account, name = company name + " Org Unit" |
| **Parent-child accounts** | Parent → org unit, children → sub-org units |
| **Departments/divisions** | Each department → org unit under the parent |
| **No contracts in source** | Create a default contract scope linked to the CL DocumentId |
| **PO Number in source** | Map to custom field `PO Number`, enabled=true |
| **Cost center in source** | Map to custom field `Cost Center`, enabled=true |

## Output Template

```markdown
# Organization Unit (B2B) Mapping — [Customer Name]

## Hierarchy Strategy
- Structure: [flat/one-level/multi-level]
- Org unit naming convention: [describe]
- Source field for hierarchy: [field or "none — flat"]

## Org Unit Mapping
| Source Field | Target | Transform | Notes |
|-------------|--------|-----------|-------|
| | name | | |

## Contract Scope
- Strategy: [one contract per org, shared contracts, etc.]
- Source of contract ID: [CL DocumentId always]

## Custom Fields
| Custom Field Name | Enabled | Required | Source Field | Notes |
|-------------------|:-------:|:--------:|-------------|-------|
| PO Number | | | | |
| Cost Center | | | | |
| Release | | | | |
| Location | | | | |
| [additional] | | | | |

## Hierarchy Diagram (if multi-level)
[Mermaid or text diagram of the org structure]

## Risks
1. [risk]
```

## Code Traceability — Reference Implementation

This skill's target schema is exactly what
`reference-implementation/migration_engine.py::import_single_organization`
orchestrates and what
`reference-implementation/adapters/vtex_adapter.py` calls. Every step
listed above maps to one of these methods.

| Target Operation | Adapter Method | Endpoint |
|------------------|----------------|----------|
| **Org Unit creation** (root) | `create_org_unit` | `POST /api/organization-units/v1` |
| **Org Unit creation** (child) | `create_org_unit` then `move_org_unit` | `POST /api/organization-units/v1` + `PATCH /api/organization-units/v1/{id}/move` |
| **Contract Scope** | `add_contract_scope` | `POST /api/organization-units/v1/{ouId}/scopes/contractIds` |
| **Address Scope** | `add_address_scope` | `POST /api/organization-units/v1/{ouId}/scopes/addresses` |
| **Price-table Scope** (opt-in) | `add_price_table_scope` | `POST /api/organization-units/v1/{ouId}/scopes/priceTables` |
| **Payment-system Scope** (opt-in) | `add_payment_system_scope` | `POST /api/organization-units/v1/{ouId}/scopes/paymentSystemIds` |
| **Buyer attach** (opt-in) | `attach_user_to_org_unit` | `POST /api/vtexid/organization-units/{ouId}/users` |

## Validation Checklist

- [ ] Hierarchy strategy is defined (flat vs. nested)
- [ ] Org unit naming convention is consistent and deterministic
- [ ] Contract scope links to CL DocumentId (not a source system ID)
- [ ] Custom fields are defined with enabled/required flags
- [ ] If source has no hierarchy, a flat strategy is documented
