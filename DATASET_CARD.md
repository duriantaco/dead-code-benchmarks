# Dead Code Benchmark Dataset Card

## Summary

- Dataset id: `skylos-deadcode-seed`
- Current stage: `candidate`
- Location: `dead_code_benchmarks/`
- Scope today: 6 manually audited Python cases
- Public splits today:
  - `dev`: `requests`, `httpx`, `click`, `flask`
  - `test`: `tqdm`, `rich`
  - `hidden`: empty

This dataset is a repo-level dead-code benchmark candidate for evaluating dead-symbol detectors on real open-source repositories. It is designed as a high-trust benchmark rather than as a large-scale training corpus.

## Motivation

The benchmark exists to measure dead-code detection quality on frozen real repositories with evidence-backed labels.

The main design goals are:

1. repo-level evaluation, not snippet-only evaluation
2. manual label decisions with per-label evidence
3. reproducibility from pinned upstream commits
4. explicit handling of ambiguity around public API and external consumers
5. support for both mixed dead/alive cases and zero-dead precision guards

## Composition

Current checked-in cases:

- `requests`: mixed real-unused-symbol case
- `httpx`: zero-dead precision slice
- `tqdm`: mixed real-unused-symbol public test case
- `click`: mixed real-unused-symbol case with a conservative dead internal helper
- `flask`: mixed real-unused-symbol case with explicit dynamic framework labels
- `rich`: mixed real-unused-symbol public test case with conservatively filtered candidate labels

Current label taxonomy:

- `dead`
- `alive`
- `alive_dynamic`
- `uncertain_external`
- `ignore_generated`

Current verification taxonomy:

- `draft_import`
- `single_review`
- `dual_review`
- `adjudicated`

Current scored benchmark units:

- symbol-level labels on frozen repos

Out of scope today:

- line/span-level unreachable control-flow annotations
- multi-language release balance
- a hidden holdout split

## Collection Process

Each case is built from a pinned upstream repository and commit.

Manual workflow:

1. choose candidate symbols from manual inspection, tool outputs, and any prior candidate pools
2. re-check each candidate against the pinned commit
3. apply the rubric in `LABELING_GUIDE.md` before assigning a scored label
4. record exact evidence with file paths and line references
5. write a case audit log in `manual_reviews/<case-id>.md`
6. run the dataset validator and fix any split, evidence, or review-policy failures
7. run deletion validation for scored dead labels where feasible
8. run focused smoke validation for scored alive labels where feasible
9. write an audit log describing commands, evidence, and exclusions

Any prior candidate pool is treated as input only, not automatic gold truth.

## Intended Use

Intended uses:

- benchmarking dead-code tools on repo-level OSS subjects
- measuring precision/recall/F1 on manually audited symbols
- studying false positives on alive-only precision slices
- comparing static-only vs trace-assisted dead-code detectors

Not intended uses:

- model training at scale
- claiming ecosystem-wide dead-code prevalence
- replacing independent human review for production code deletion
- benchmarking unreachable control flow, which should live in a separate track

## Scoring Policy

Headline metrics should score only `scored: true` labels.

Scoring rules:

1. `dead` is the positive class
2. `alive` and `alive_dynamic` are the negative class
3. `uncertain_external` and `ignore_generated` are excluded
4. predictions on excluded or unknown symbols should be reported separately

The included scorer in `tools/score_predictions.py` follows this policy.

## Provenance And Licensing

This dataset stores benchmark metadata, labels, and audit notes. It does not need to redistribute full upstream repository snapshots.

Each case records:

- upstream repository
- repository URL
- pinned commit
- upstream license identifier

Publishing guidance:

1. distribute labels and audit metadata, not vendored upstream source trees, unless license review explicitly approves that packaging
2. keep upstream repo URLs and commit SHAs in the public release
3. preserve upstream license attribution in the case metadata

## Quality Bar

What the current dataset already has:

- pinned commits
- manually written case files
- per-label evidence
- audit logs
- a labeling guide with minimum evidence rules
- validator-enforced split and evidence checks
- deletion validation on scored dead labels where claimed
- a repo-disjoint public `test` split with more than one holdout repo

What is still missing before `benchmark_ready`:

- independent dual review on scored dead labels
- more repos and more total labels
- a hidden holdout split
- a separate unreachable-control-flow track
- broader language coverage

## Limitations

- still small scale: only 6 cases today
- single-review only
- Python-only today
- some validation slices are focused smoke checks rather than full upstream test suites
- candidate selection still starts from preselected candidate pools, which can bias coverage if not broadened in later versions
- candidate generation is still pool-first rather than coverage-first, so current metrics should be treated as curated benchmark results rather than representative ecosystem prevalence estimates
- the public test split is still thin and should not be used as the basis for leaderboard-style claims

## Maintenance

Recommended versioning policy:

1. never silently mutate existing labels
2. add new cases or change labels only in explicit version bumps
3. keep changelog notes for label additions, removals, and adjudications
4. revalidate the manifest and case files before every release

Current release recommendation:

- treat the dataset as `v0.x` candidate quality until an independent second reviewer signs off on the scored dead labels
- avoid publishing a single cross-track headline score without also reporting per-track metrics
