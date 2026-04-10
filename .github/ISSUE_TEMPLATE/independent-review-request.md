---
name: Independent review request
about: Request an independent review of one benchmark case or a small set of scored labels
title: "Request independent review of <case-id>"
labels: ["review-request"]
assignees: []
---

## Summary

Requesting an independent review of a single benchmark case or a tightly scoped set of scored labels.

Recommended default:

- review 1 case, not the whole dataset
- focus on scored `dead` labels first
- leave `agree`, `disagree`, or `uncertain` notes with short reasoning

## Case

- Case id:
- Task track:
- Priority: `normal` / `high`

## Reviewer Time Estimate

- Estimated time: `30 min` / `60 min` / `90 min`

## Starting Files

- Case JSON: `cases/<case-id>.json`
- Audit log: `manual_reviews/<case-id>.md`
- Labeling guide: `LABELING_GUIDE.md`

## Reviewer Workflow

1. Clone this repository.
2. Run `python3 tools/validate_dataset.py --manifest manifest.json`.
3. Read `LABELING_GUIDE.md`.
4. Open the case JSON and matching audit log.
5. Clone the upstream repository from the case `source.repo_url`.
6. Check out the exact `source.commit`.
7. Re-run the search, test, and runtime-smoke commands from the audit log.
8. Record `agree`, `disagree`, or `uncertain` for each scored `dead` label.
9. Add short notes for any disagreement or uncertainty.

## What To Review

- [ ] All scored `dead` labels in the case
- [ ] Any disputed `alive_dynamic` labels
- [ ] Audit-log commands reproduced cleanly
- [ ] Evidence is sufficient for each scored label

## Suggested Output Format

```text
Case: <case-id>
Reviewer: <name or handle>
Date: YYYY-MM-DD

- <symbol_id>: agree
  Reason: <short note>
```

## Maintainer Notes

- Current verification status:
- If the reviewer agrees, update matching labels from `single_review` to `dual_review`.
- If the reviewer disagrees, keep both reviews and resolve as `adjudicated`.
- Re-run `python3 tools/validate_dataset.py --manifest manifest.json` after updating reviews.
