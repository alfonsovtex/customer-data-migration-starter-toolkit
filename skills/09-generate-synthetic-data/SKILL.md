---
name: generate-synthetic-data
description: >-
  Generate synthetic test accounts matching the customer's source data format and
  distribution. Use after transformations are generated (Skill 08) to create test
  data for benchmarking without needing real customer data.
---

# Generate Synthetic Test Data

You are generating synthetic customer accounts for migration testing. The synthetic data must match the real source data format exactly, use realistic but fake values, and cover the full range of account sizes.

## Prerequisites

- Skill 00 output: field inventory and address distribution
- Skill 08 output: transformation code (to verify the synthetic data parses correctly)
- Account size distribution from the customer (if available)

## What To Generate

A Python script `generate_synthetic_accounts.py` that produces JSON files matching the exact format the transformation code expects.

### Tier Structure

Generate accounts in tiers based on address count:

| Tier | Accounts | Addresses Each | Purpose |
|------|:--------:|:--------------:|---------|
| Small | 50 | 5 | Baseline throughput |
| Medium | 50 | 50 | Standard accounts |
| Large | 50 | 100 | Large account behavior |
| Very Large | 10 | 150 | Stress testing |
| **Total** | **160** | | |

Adjust tiers if the customer's real distribution differs significantly.

### Data Generation Rules

1. **Account IDs use prefix `88`** — identifies synthetic data, easy to filter and delete.
2. **Realistic but fake values** — use real US cities/states/zips, plausible company names, valid phone formats.
3. **Reproducible** — use a fixed random seed (default: 42) so results are repeatable.
4. **Every field populated** — fill every field the source data would have, including optional ones. This tests the full transformation path.
5. **Varied boolean distributions** — don't set all booleans to the same value. Randomize to test both true and false paths.

### Output Structure

```
synthetic-accounts/
├── manifest.json          — tier breakdown, generation metadata, seed
├── small/
│   ├── 8800000.json
│   ├── 8800001.json
│   └── ...
├── medium/
│   ├── 8810000.json
│   └── ...
├── large/
│   ├── 8820000.json
│   └── ...
└── very-large/
    ├── 8830000.json
    └── ...
```

## Validation

After generating:
- [ ] Each JSON file parses without error through the transformation code (Skill 08)
- [ ] Manifest.json accurately reflects what was generated
- [ ] Account IDs are unique across all tiers
- [ ] Address counts match the tier specification
- [ ] All required fields are populated in every record
