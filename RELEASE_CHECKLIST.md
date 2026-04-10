# Release Checklist

Use this checklist before describing the dataset as a public benchmark release.

## Independent Review

- Every scored `dead` label has been reviewed by a second human reviewer.
- Every disputed `alive_dynamic` label has been reviewed by a second human reviewer.
- Any disagreement is recorded as `adjudicated` in the case JSON.
- The second reviewer has read the corresponding manual review log for each case.

## Dataset Integrity

- `python3 tools/validate_dataset.py --manifest manifest.json` passes.
- Every case in the manifest exists and loads cleanly.
- Every candidate or benchmark-ready case has a matching `manual_reviews/<case-id>.md` file.
- Every scored label has evidence and at least one review entry.
- Every candidate or benchmark-ready case is pinned to a commit SHA.
- Every case appears in exactly one split.
- Split assignments are repo-disjoint.

## Public Benchmark Claims

- The release notes state that this is repo-level symbol evaluation, not snippet classification.
- The release notes state which tracks are included.
- Reported metrics include per-track numbers when multiple tracks are scored together.
- The release notes do not claim exhaustive whole-repo dead-code coverage for the included projects.

## Holdout Quality

- Public `test` contains more than one repo before leaderboard-style claims are made.
- A `hidden` split exists before competitive or leaderboard-style evaluation is published.
- Zero-dead precision slices are reported separately from mixed dead/alive cases.

## Evidence Quality

- Every scored `dead` label has repo-wide search evidence.
- Every scored `dead` label has delete-and-test or an explicit `runtime_validation_infeasible` exception with notes.
- Every scored `alive` label has direct call-site, import-site, package-export, or test evidence.
- Every scored `alive_dynamic` label has concrete framework or runtime evidence.
- Every public API ambiguity is excluded or labeled `uncertain_external`.
- Labels follow the rubric in `LABELING_GUIDE.md`.

## Signoff Record

Primary reviewer:

- Name:
- Date:
- Cases reviewed:
- Notes:

Independent reviewer:

- Name:
- Date:
- Cases reviewed:
- Notes:
