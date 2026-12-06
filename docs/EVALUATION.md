# Proposed pilot evaluation

## Hypotheses (not observed results)

| Metric | Proposed target | Definition |
|---|---:|---|
| Task time | 25% reduction | (manual baseline median − prototype median) / baseline median |
| Re-entry | 20% reduction | (baseline duplicate field entries − prototype duplicate field entries) / baseline entries |
| Acceptance | 90% pass | Defined user acceptance cases passed / total cases |

## Procedure

Use a set of standardized fictional records and an identical task checklist in both conditions. Counterbalance task order where feasible, measure elapsed time, count field entries and mistakes, and collect feedback. Do not collect actual personnel or operational information. Use a manually reviewed comparison; any missing data is marked missing rather than replaced.

## Acceptance cases

1. Local launch with no external dependency.
2. Separate credentials for the operator and reviewer.
3. Operator can create a fictional document.
4. Search finds an expected fixture.
5. Draft is created and remains pending.
6. Operator cannot approve.
7. Reviewer can approve or reject.
8. Only approved reports are included in reviewer export.
9. Audit verification detects a modified record.
10. Local restart preserves stored records.

A failing critical access-control case blocks further rollout irrespective of the aggregate percentage. Engineering test results do not imply these human acceptance cases have been independently witnessed.
