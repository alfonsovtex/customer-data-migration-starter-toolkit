---
description: Bind existing VTEX product collections to your buyer organizations to scope each org's catalog (e.g. "ACME can only buy from the Office Supplies collection"). Requires the collections to already exist on the target VTEX account; this skill does not create them or populate them with SKUs.
when_to_use: After you've loaded organizations with the starter toolkit AND have at least one product collection configured in VTEX Admin → Catalog → Collections. Use this to scope each org unit's purchasable catalog.
requires_platform_setup: true
---

# Bind Product Collections to Org Units

## What this skill does

Wires each loaded buyer organization's parent Org Unit to one or more
existing product collections, using the standard `collectionIds` scope.
After running it, the storefront B2B context for users in that
organization will only show products that are members of the assigned
collection(s). This is the canonical way to do "this org can only buy
office supplies, that org can only buy IT hardware" without per-product
permission lists.

This is a **binding** skill. It does not create the collections, and it
does not put SKUs in them. Both of those are catalog setup concerns
that need to happen on the target VTEX account before this skill is
useful.

## Why we don't auto-create collections

A collection is just a label in VTEX's catalog. It becomes useful when
SKUs (or categories or brands) are members of it. Synthesizing an empty
collection would let us demo the binding API but would result in an
empty B2B catalog at storefront time — confusing for partners. The
starter toolkit is explicit: bring your own collections (with at least
some SKUs in them), we'll wire them to the right orgs.

## Platform prerequisites

Before running this skill, the partner needs at least one product
collection on the target account, with at least a handful of SKUs.
Three ways:

1. **VTEX Admin UI** — `Admin → Catalog → Collections → New collection`.
   Add SKUs by SKU ID, by category, or by brand. The collection gets a
   numeric system-assigned ID (the `collectionId`).

2. **Catalog quickstart MCP** — if the partner has the VTEX MCP for
   Catalog enabled, they can ask the agent: *"Create a 'Demo B2B
   Collection' with the first 50 SKUs of the catalog"*. The MCP will
   create the collection and import the SKUs in one shot.

3. **Direct API call** — for headless / scripted setups:
   ```bash
   curl -X POST \
     "https://{account}.vtexcommercestable.com.br/api/catalog/pvt/collection" \
     -H "X-VTEX-API-AppKey: ..." \
     -H "X-VTEX-API-AppToken: ..." \
     -H "Content-Type: application/json" \
     -d '{ "Name": "Demo B2B Collection", "Searchable": true, "Highlight": false, ... }'
   ```
   Then `POST /api/catalog/pvt/collection/{collectionId}/stockkeepingunit/importinsert`
   with a CSV of SKU IDs to populate it.
   See `apispec/catalog-api.json` for the full request schemas.

### Verifying collections exist

```bash
curl -sS \
  "https://{account}.vtexcommercestable.com.br/api/catalog/pvt/collection" \
  -H "X-VTEX-API-AppKey: ..." \
  -H "X-VTEX-API-AppToken: ..."
```

You'll get back a list of collections with their numeric `Id`s. Copy
the IDs you want to bind.

## What this skill does (technical)

Once you have the collection IDs, binding to an org unit is one call
per org:

```bash
POST /api/organization-units/v1/{ouId}/scopes/collectionIds
body: { "ids": ["12345", "67890"] }
```

This is the **same scope mechanism** the starter toolkit already uses
for `contractIds`, `addresses`, and (optionally) `paymentSystemIds` and
`priceTables`. The IDs are the integer collection IDs, sent as strings.

## How to invoke this skill

1. Ask the user for a list of collection IDs (or a CSV mapping
   `org_source_id -> [collection_id, collection_id]`).
2. For each loaded organization in their last starter-load report, call
   `POST /scopes/collectionIds` on the parent OU.
3. Optionally also call it on each child OU if the user wants
   department-level scoping.
4. Report the bindings as a markdown table:
   `org | collections_bound | scope_status`.

## Example invocation

```bash
# After loading orgs:
python3 scripts/customer_starter_importer.py --env stage --files synthetic-data/

# Then:
python3 scripts/bind_collections.py --env stage \
  --report reports/starter_load_stage_*.json \
  --collection-ids 12345,67890
```

## What this skill does NOT do

- It does NOT create collections (catalog setup is partner work).
- It does NOT put SKUs in collections (catalog setup is partner work).
- It does NOT scope by SKU directly. If a partner needs per-SKU buyer
  visibility rules, they're in trade-policy / custom-MD territory —
  **reach out for the extended toolkit**.
- It does NOT validate that IDs exist before binding (an invalid ID
  will be accepted by the scope API but won't filter anything at
  storefront time).
