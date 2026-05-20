---
name: analyze-source-data
description: >-
  Analyze customer source data files (CSV, JSON, DB exports) and produce a structured
  data dictionary, field inventory, and quality report. Use when starting a new
  migration project and the customer has provided their raw data or schema.
---

# Analyze Source Data

You are analyzing a customer's source data to build a complete data dictionary before mapping to the target platform. Your job is to inventory every field, assess data quality, and flag issues.

## What You Need

The customer should provide one or more of:
- Raw data exports (CSV, JSON, XML, Parquet)
- Database schema definitions (DDL, ERD diagrams)
- API response samples
- Spreadsheet data dictionaries
- Sample records (at least 10-20 for each entity type)

## Process

### Step 1: Inventory All Fields

For every field in the source data, record:

| Source Field | Data Type | Sample Values (3+) | Null % | Unique % | Notes |
|-------------|-----------|-------------------|--------|----------|-------|
| *field_name* | *varchar/int/bool/...* | *actual values* | *estimated* | *estimated* | *patterns* |

### Step 2: Identify Entity Boundaries

Source data may be flat (one big table) or normalized (multiple tables). Identify:

1. **What represents an organization/account/customer?** — Find the primary key for the top-level entity.
2. **What represents an address?** — Is it embedded in the same row, or a separate table?
3. **What represents business rules/flags?** — Boolean columns, permission columns, configuration.
4. **What represents delivery/shipping preferences?** — Per-organization or per-address?

### Step 3: Assess Data Quality

For each field, flag:
- **Type inconsistency**: Is a "boolean" stored as "Y/N", "true/false", "1/0", or mixed?
- **Missing required data**: Are mandatory fields (email, name, address) empty?
- **Format issues**: Phone numbers with/without country codes, postal codes with/without dashes
- **Encoding**: Unicode issues, special characters, HTML entities in text fields
- **Duplicates**: Same account ID appearing multiple times (duplicates vs. multiple addresses?)

### Step 4: Count and Profile

Produce a profile summary:
- Total records / unique organizations
- Address count distribution (min, max, avg, median, p95)
- Records with missing critical fields
- Boolean fields: distribution of true/false/null

## Output Template

Produce this exact structure:

```markdown
# Source Data Dictionary — [Customer Name]

## Summary
- **Source system:** [name/type]
- **Total records:** [count]
- **Unique organizations:** [count]
- **Total addresses:** [count]
- **Date range:** [oldest to newest record]
- **Data quality score:** [HIGH/MEDIUM/LOW] — [one-line justification]

## Field Inventory

| # | Source Field | Type | Non-Null % | Sample Values | Maps To (initial guess) | Quality Flag |
|:-:|-------------|------|:----------:|---------------|------------------------|:------------:|
| 1 | | | | | | |

## Entity Structure (Inferred)
- Organization key: [field name]
- Address key: [field name or "embedded in org record"]
- Rules/flags: [list of boolean/config fields]

## Data Quality Issues
1. [Issue]: [count affected] records — [severity: BLOCKER/WARNING/INFO]

## Address Distribution
| Range | Count | % |
|-------|------:|--:|

## Recommended Next Steps
1. Run Skill 01 (Extract Business Rules) with [specific documents]
2. Start mapping with Skill 02 (Map to Client) using [identified org fields]
```

## Validation Checklist

Before marking this step complete:
- [ ] Every field in the source data appears in the field inventory
- [ ] At least 3 sample values per field (from real data, not invented)
- [ ] Entity boundaries are identified (org, address, rules, delivery)
- [ ] Data quality issues are flagged with severity and record count
- [ ] Address distribution is profiled (this drives the migration timeline)
