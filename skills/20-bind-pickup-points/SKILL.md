---
description: Bind existing VTEX Logistics pickup points to your buyer organizations as named pickup locations (e.g. store pickup, will-call counter). Requires the pickup points to already exist on the target VTEX account; this skill does not create them.
when_to_use: After you've loaded organizations with the starter toolkit AND have at least one pickup point configured in VTEX Admin → Logistics → Pickup Points. Use this to associate org units with the locations they're allowed to pick up from.
requires_platform_setup: true
---

# Bind Pickup Points to Org Units

## What this skill does

Adds a "Pickup Points" association layer on top of an already-loaded
buyer organization. After running it, each Org Unit knows which pickup
locations its buyers are allowed to use — useful for store-pickup,
will-call counter, or named-warehouse-pickup scenarios.

This is purely a **binding** skill. It does not create pickup points. The
pickup points have to exist in VTEX before you can bind them.

## Why we don't auto-create pickup points

Pickup points are tied to the store's logistics topology: a docking
configuration, an inventory reservation rule, a delivery polygon, opening
hours, and (often) a real-world physical address. Synthesizing all of
this would feel real to the partner but would not actually let buyers
pick up anything because the inventory side is missing. The starter
toolkit is honest about that gap: bring your own pickup points, we'll
wire them to the org unit.

## Platform prerequisites

Before running this skill, the partner needs at least one configured
pickup point. Three ways to do that on a fresh demo account:

1. **VTEX Admin UI** — `Admin → Logistics → Inventory & shipping → Pickup
   points → New pickup point`. Fill in the name, address, and a delivery
   polygon. The pickup point gets a partner-chosen ID (the `pickupPointId`).

2. **Catalog quickstart MCP / `vtex.cli`** — if the partner has the VTEX
   developer CLI configured, they can `vtex demo store import` to load a
   sample store config that includes 2-3 pickup points out of the box.

3. **Direct API call** — for headless / scripted setups:
   ```bash
   curl -X PUT \
     "https://{account}.vtexcommercestable.com.br/api/logistics/pvt/configuration/pickuppoints/{pickupPointId}" \
     -H "X-VTEX-API-AppKey: ..." \
     -H "X-VTEX-API-AppToken: ..." \
     -H "Content-Type: application/json" \
     -d '{ "name": "Demo Store - Downtown", "address": {...}, ... }'
   ```
   See `apispec/logistics-api.json` for the full request body schema.

### Verifying pickup points are configured

```bash
curl -sS \
  "https://{account}.vtexcommercestable.com.br/api/logistics/pvt/configuration/pickuppoints/_search" \
  -H "X-VTEX-API-AppKey: ..." \
  -H "X-VTEX-API-AppToken: ..."
```

You should see at least one entry. Copy the `id` of each pickup point
you want to bind to an org. These IDs are partner-chosen at creation
time and can be readable strings (e.g. `downtown-store`,
`warehouse-east`).

## What this skill does (technical)

Once you have the pickup-point IDs, binding to an org unit is one API
call per scope per org:

```bash
POST /api/organization-units/v1/{ouId}/scopes/customFields
body: { "ids": ["pickup-id-1", "pickup-id-2"] }
```

The `customFields` scope on an org unit accepts arbitrary string keys.
We use it here as a "pickup-points-allowed" association. (VTEX is moving
toward formalizing this with a dedicated `pickupPoints` scope; until
then, `customFields` is the canonical place.)

## How to invoke this skill

1. Ask the user for a list of pickup-point IDs (or a CSV mapping
   `org_source_id -> [pickup_id, pickup_id]`).
2. For each loaded organization in their last starter-load report, call
   the `customFields` scope endpoint with the chosen pickup-point IDs.
3. Report the bindings as a markdown table:
   `org | pickup_points_bound | scope_status`.

## Example invocation

```bash
# After loading orgs:
python3 scripts/customer_starter_importer.py --env stage --files synthetic-data/

# Then:
python3 scripts/bind_pickup_points.py --env stage \
  --report reports/starter_load_stage_*.json \
  --pickup-ids downtown-store,warehouse-east
```

## What this skill does NOT do

- It does NOT create pickup points (you do that yourself, see prereqs).
- It does NOT validate that the IDs you pass actually exist (a bad ID
  will get accepted by the scope API but won't show anything in
  storefront pickup lookups).
- It does NOT push inventory or delivery promise rules — those are
  separate logistics concerns.
