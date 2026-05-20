---
name: run-migration
description: >-
  Execute the full production migration with monitoring, checkpointing, and
  verification. Use after benchmark is complete (Skill 10) and the execution
  plan is architect-approved.
---

# Run Migration

You are executing the production data migration. This skill covers the execution process, monitoring, error handling, and post-migration verification.

## Prerequisites

- Benchmark complete (Skill 10) — concurrency sweet spot identified
- All entity mappings approved by architect (Skills 02-07)
- Transformation code tested against synthetic data (Skill 08)
- Target environment confirmed and credentials configured
- Processing window coordinated with platform operations

## Execution Checklist

### Pre-Migration

- [ ] Source data exported and validated (Skill 00 quality report shows no blockers)
- [ ] Transformation code tested end-to-end with real sample data
- [ ] Benchmark confirms zero 429s at target concurrency
- [ ] Cleanup script tested (can delete all test data)
- [ ] Monitoring dashboard configured (API response times, retry rates)
- [ ] Processing window confirmed with platform operations team

### Migration Execution

#### Recommended Order: Smallest Accounts First

1. **Phase 1:** Small accounts (1-10 addresses) — high throughput, immediate visible progress
2. **Phase 2:** Medium accounts (11-100 addresses)
3. **Phase 3:** Large accounts (101-500 addresses)
4. **Phase 4:** Very large accounts (500+ addresses)
5. **Phase 5:** Mega accounts (5,000+ addresses) — long-running, low parallelism utilization

#### Monitoring During Execution

Every 15 minutes, check:
- [ ] Average API response time < 500ms (alert if > 1000ms)
- [ ] Retry rate < 5% (alert if > 10%)
- [ ] Zero 429 errors (halt if sustained 429s appear)
- [ ] Success rate > 99% per batch
- [ ] No response time degradation trend

#### Between Phases

- Pause 30-60 minutes for indexer catch-up
- Verify a sample of loaded data via API spot-check
- Review error logs from the completed phase
- Reprocess any failed accounts before starting next phase

### Post-Migration Verification

#### Spot-Check Protocol

Sample accounts from each tier and verify via API:
1. CL record exists with correct fields
2. AR record exists with correct boolean flags
3. Organization Unit exists with contract scope
4. Address count matches source
5. DR records exist and are linked to correct AD records
6. Custom fields are set correctly

#### QA Report Template

```markdown
# Migration QA Verification — [Customer Name]

## Summary
| Metric | Value |
|--------|-------|
| Total accounts loaded | |
| Success rate | |
| Failed accounts | |
| Accounts spot-checked | |
| Spot-check pass rate | |

## Per-Tier Results
| Tier | Loaded | Failed | Spot-Checked | Issues |
|------|:------:|:------:|:------------:|:------:|

## Spot-Check Details
| Account | Tier | CL | AR | B2B | Addresses | DR | Custom | Result |
|---------|------|:--:|:--:|:---:|:---------:|:--:|:------:|:------:|

## Issues Found
| # | Account | Issue | Severity | Resolution |
|:-:|---------|-------|:--------:|------------|

## Cleanup Instructions
[How to clean up test data if this was a dry run]
```

## Error Handling

| Error Type | Action |
|-----------|--------|
| Transient (408, 409, 429) | Automatic retry with backoff — script handles this |
| Persistent failure (5 retries exhausted) | Log to reprocess file, continue with next account |
| Authentication error (401, 403) | Halt immediately — credential issue |
| Server error (500, 502, 503) | Pause 5 minutes, retry. If persistent, halt and contact platform ops |
| Data validation error | Log with full payload, skip account, add to reprocess queue |

## Reprocessing

After the main migration, reprocess failed accounts:
1. Review the reprocess file — categorize failures (data issues vs. transient errors)
2. Fix data issues in the source, regenerate payloads
3. Rerun only the failed accounts at low concurrency (5-10)
4. Spot-check all reprocessed accounts

## Validation Checklist

- [ ] All accounts loaded or accounted for in the reprocess file
- [ ] Spot-check sample covers all tiers (at least 2 accounts per tier)
- [ ] All spot-checked accounts pass verification
- [ ] Error rate < 1% (remaining failures are documented with root cause)
- [ ] QA report generated and reviewed by architect
