# AI Skills -- Customer Data Migration Starter Toolkit

The skills in this folder guide an AI assistant (Cursor, Claude, or
similar) through the steps of mapping source customer data into the
**starter toolkit's** target format.

These skills are a **subset** of the full skill library. They cover
only what the starter toolkit can load: CL + Org Unit + Address. For
AR / DR / custom-field mapping skills (and the broader 16-skill
library), **reach out for the extended toolkit**.

## Skills included in the starter

The starter skills come in two clearly-marked groups:

### Group A — no platform setup required

These skills work on any vanilla VTEX account. The starter toolkit's
default load (CL + Org Unit + Addresses + scopes) only needs these.

| Skill | When to use |
|-------|-------------|
| `00-analyze-source-data` | First step — inspect the customer's raw data, build a data dictionary |
| `02-map-client` | Map source columns → CL entity fields |
| `04-map-organization-unit` | Decide how Org Unit names + scopes map from the source |
| `05-map-address` | Map source address fields → AD entity fields |
| `09-generate-synthetic-data` | Build a small mock dataset for end-to-end testing |
| `11-run-migration` | Execute the load with monitoring + sanity checks |

### Group B — requires platform pre-setup

These skills bind to resources that have to exist on the target VTEX
account *before* you run them. They're optional add-ons. Each skill's
`SKILL.md` documents exactly what to create first (UI path, MCP option,
or direct API call).

| Skill | What you need to create first |
|-------|------------------------------|
| `20-bind-pickup-points` | At least one Pickup Point in `Admin → Logistics → Pickup Points` |
| `21-bind-collections` | At least one Catalog Collection in `Admin → Catalog → Collections` (with SKUs) |

## Workflow

```
Source CSV/JSON
       |
       v
[00. Analyze source data]    <- understand what you have
       |
       v
[02. Map client]             <- columns -> CL fields
       |
       v
[04. Map organization unit]  <- what's an "Org Unit" in your data?
       |
       v
[05. Map address]            <- columns -> AD fields
       |
       v
[09. Generate synthetic data]<- build small test set
       |
       v
[11. Run migration]          <- execute with monitoring
       |
       v
   Verify in Admin
```

## How to install

### Cursor

```bash
cp -r skills/* ~/.cursor/skills/
```

After restart, the skills become available in chat: ask "use the
02-map-client skill" or trigger automatically by topic.

### Claude

Open a fresh thread and paste the contents of one `SKILL.md` at a time
as a system message. Then have a conversation about the source data.

### Any AI

Each `SKILL.md` is self-contained Markdown. Paste it into your AI
tool's system prompt or include it in a conversational thread.

## What's NOT in the starter skills

The following live in the **extended toolkit** (reach out if you need it):

- `01-extract-business-rules` — decode flag dictionaries (often
  client-specific)
- `03-map-account-rules` — map source → AR entity (custom MD)
- `06-map-delivery-rules` — map source → DR entity (custom MD)
- `07-map-custom-fields` — map source → customFieldSettings (custom MD)
- `08-generate-transformations` — build transformation code
- `10-run-benchmark` — multi-phase performance testing

## Cross-referencing toolkits

If your customer needs anything beyond CL + AD + Org Unit:

| Need | Where it lives |
|------|---|
| Custom Master Data fields per organization | Extended toolkit (reach out) |
| Account-level boolean flags (sourcing, permissions) | Extended toolkit (reach out) |
| Per-address delivery rules | Extended toolkit (reach out) |
| Custom fields on B2B order forms (PO, Cost Center) | Extended toolkit (reach out) |
