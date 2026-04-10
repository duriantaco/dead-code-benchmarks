# Contributing

This repository accepts two main kinds of contributions:

1. adding or revising benchmark cases
2. independently reviewing existing scored labels

Use [README.md](/Users/oha/dead_code_benchmarks/README.md) for the dataset overview and release position. Use this file for the working process.

## Before You Start

- Read [DATASET_CARD.md](/Users/oha/dead_code_benchmarks/DATASET_CARD.md).
- Read [LABELING_GUIDE.md](/Users/oha/dead_code_benchmarks/LABELING_GUIDE.md).
- Run `python3 tools/validate_dataset.py --manifest manifest.json`.
- If you want a quick sanity check of the scorer, run `python3 tools/score_predictions.py --predictions tools/predictions.example.json --split all --format text`.

## Contributing New Or Updated Cases

1. Freeze the upstream repository at a commit SHA.
2. Create or update `cases/<case-id>.json`.
3. Create or update `manual_reviews/<case-id>.md`.
4. Record exact evidence with file paths and line numbers.
5. Keep `dead` labels conservative. Exclude ambiguous public API or external-consumer cases as `uncertain_external`.
6. Run deletion validation for scored `dead` labels where feasible.
7. Run focused smoke checks for scored `alive` or `alive_dynamic` labels where feasible.
8. Update `manifest.json` if the case set or split assignment changes.
9. Run `python3 tools/validate_dataset.py --manifest manifest.json`.

## Independent Review

Independent review is the path from `single_review` toward `dual_review` or `adjudicated`.

Reviewers do not need to relabel the entire dataset. A good review pass can cover a single case.

Maintainers can open a GitHub issue using [.github/ISSUE_TEMPLATE/independent-review-request.md](/Users/oha/dead_code_benchmarks/.github/ISSUE_TEMPLATE/independent-review-request.md) when requesting a review from an outside contributor.

Recommended starting cases:

- `click`
- `flask`
- `rich`

These are small enough for a first pass and already have concrete audit logs.

## Reviewer Workflow

1. Clone this repository.
2. Read [LABELING_GUIDE.md](/Users/oha/dead_code_benchmarks/LABELING_GUIDE.md).
3. Pick one case JSON in `cases/` and the matching audit log in `manual_reviews/`.
4. Clone the upstream repository listed in the case `source.repo_url`.
5. Check out the exact `source.commit`.
6. Re-run the search, test, and runtime-smoke commands from the audit log.
7. For each scored `dead` label, record one of:
   - `agree`
   - `disagree`
   - `uncertain`
8. Add a short note explaining why.
9. If you also review `alive_dynamic` labels, focus on whether the dynamic/framework evidence is concrete rather than speculative.

## What Reviewers Should Submit

The minimum useful review output is:

- case id
- reviewer name or handle
- review date
- decision for each scored `dead` label
- short notes for any disagreement or uncertainty

Acceptable submission formats:

- a GitHub issue comment
- a pull request comment
- a small markdown file
- a patch updating the `reviews` arrays in the case JSON

## Suggested Review Note Format

```text
Case: click
Reviewer: <name>
Date: YYYY-MM-DD

- src/click/_compat.py::_default_text_stdin: agree
  Reason: repo-wide search found only the definition and the pruned-tree checks reproduced.
```

## Updating Review State

After an independent review:

1. add the reviewer decision to the label `reviews` array
2. if the reviewer agrees with the current scored label, move `verification_status` from `single_review` to `dual_review`
3. if reviewers disagree, keep both reviews, resolve the dispute, and mark the label `adjudicated`
4. rerun `python3 tools/validate_dataset.py --manifest manifest.json`

## Public Release Position

The current repo is suitable for a public `candidate` release.

Do not describe it as `benchmark_ready` until the requirements in [RELEASE_CHECKLIST.md](/Users/oha/dead_code_benchmarks/RELEASE_CHECKLIST.md) are met.
