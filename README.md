# Dead Code Benchmark Dataset Proposal

This directory defines the target format for a benchmark-grade dead-code dataset.

Current status: the checked-in suite is a conservative `candidate` dataset, not a `benchmark_ready` public release. If older benchmark labels are imported into this format, they must remain draft data until evidence, reviewer provenance, adjudication history, and frozen split assignments are attached.

Current checked-in dataset contents:

- `manifest.json`: candidate dataset manifest with six manually audited cases
- `CONTRIBUTING.md`: contributor and independent-review workflow
- `DATASET_CARD.md`: public-facing dataset card with intended use, limitations, and provenance policy
- `LABELING_GUIDE.md`: per-label decision rubric and minimum evidence rules for conservative gold labeling
- `cases/requests.json`: manually audited `psf/requests` mixed-symbol candidate case pinned to commit `ef439eb779c1eba7cbdeeeb302b11e1e061b4b7d`
- `cases/httpx.json`: manually audited `encode/httpx` zero-dead precision slice pinned to commit `b5addb64f0161ff6bfe94c124ef76f6a1fba5254`
- `cases/tqdm.json`: manually audited `tqdm/tqdm` mixed-symbol public test case pinned to commit `75bdb6c379bcfc6c592b6342dc791a092b5d6ae0`
- `cases/click.json`: manually audited `pallets/click` conservative expansion case pinned to commit `04ef3a6f473deb2499721a8d11f92a7d2c0912f2`
- `cases/flask.json`: manually audited `pallets/flask` conservative expansion case pinned to commit `2ac89889f4cc330eabd50f295dcef02828522c69`
- `cases/rich.json`: manually audited `Textualize/rich` mixed-symbol public test case pinned to commit `fc41075a3206d2a5fd846c6f41c4d2becab814fa`
- `manual_reviews/requests.md`: audit log with commands, validation notes, and exclusion rationale
- `manual_reviews/httpx.md`: audit log with commands, validation notes, and precision-slice rationale
- `manual_reviews/tqdm.md`: audit log with commands, validation notes, and public-test-case rationale
- `manual_reviews/click.md`: audit log with commands, validation notes, and conservative candidate-filtering rationale
- `manual_reviews/flask.md`: audit log with commands, validation notes, and framework-entrypoint rationale
- `manual_reviews/rich.md`: audit log with commands, validation notes, and conservative candidate-filtering rationale
- `RELEASE_CHECKLIST.md`: independent-review and public-release checklist
- `tools/validate_dataset.py`: self-contained validator for the standalone dataset
- `tools/score_predictions.py`: benchmark scorer for predicted-dead symbol sets
- `tools/predictions.example.json`: example prediction-file format for the scorer

That means:

1. The current suite is strong enough to publish as a conservative `candidate` dataset.
2. The current suite is still not sufficient to claim a `benchmark_ready` public benchmark release.
3. Any migrated legacy labels must still be treated as draft imports until evidence is attached and reviewers sign off.

## Why this format exists

The goal is to build a benchmark that is good enough for real tool evaluation and publication:

1. Repo-level, not just snippet-level.
2. Manually labeled and manually verified.
3. Evidence-backed at the individual label level.
4. Reproducible from frozen commits.
5. Split by repository to reduce leakage.
6. Honest about uncertainty around public API and external consumers.

This proposal is informed by:

- DCE-LLM, which is useful prior art but is mostly an automatically annotated snippet dataset and explicitly treats IDE reports as unused-code gold labels.
- Lacuna, which evaluates on real applications with manually built ground truth.
- BenchFrame, which argues benchmark quality depends on explicit refinement and stronger benchmark construction practices.
- Datasheets for Datasets, which argues datasets need structured documentation, not just raw labels.

Sources:

- https://aclanthology.org/2025.naacl-long.501.pdf
- https://research.vu.nl/ws/portalfiles/portal/290152084/JavaScript_Dead_Code_Identification_Elimination_and_Empirical_Assessment.pdf
- https://arxiv.org/abs/2503.05860
- https://arxiv.org/abs/1803.09010

## Directory layout

```text
dead_code_benchmarks/
  README.md
  DATASET_CARD.md
  LABELING_GUIDE.md
  manifest.schema.json
  case.schema.json
  cases/
    <case-id>.json
  manual_reviews/
    <case-id>.md
  RELEASE_CHECKLIST.md
  templates/
    manifest.template.json
    case.template.json
  tools/
    validate_dataset.py
    score_predictions.py
    predictions.example.json
```

## Local usage

Validate the standalone dataset:

```bash
python3 tools/validate_dataset.py --manifest manifest.json
```

Score a prediction file:

```bash
python3 tools/score_predictions.py \
  --manifest manifest.json \
  --predictions tools/predictions.example.json \
  --split all \
  --format text
```

Score only the mixed dead-code track:

```bash
python3 tools/score_predictions.py \
  --manifest manifest.json \
  --predictions tools/predictions.example.json \
  --split all \
  --track real_unused_symbol \
  --format text
```

## Contributing And Review

Use [CONTRIBUTING.md](/Users/oha/dead_code_benchmarks/CONTRIBUTING.md) for:

- adding or updating cases
- independent review of scored labels
- the exact reviewer workflow for moving labels toward `dual_review` or `adjudicated`

## Dataset tracks

Each case belongs to exactly one task track:

- `real_unused_symbol`: real repositories, symbol-level dead-vs-alive judgment.
- `dynamic_alive_trap`: real or distilled hard negatives that look dead to naive tools.
- `unreachable_control_flow`: line/span-level unreachable blocks, branches, or statements.
- `zero_dead_precision`: clean repos or slices used to measure false-positive rates.
- `synthetic_stress`: planted or generated stress cases. Useful, but not primary evidence for headline claims.

## Label taxonomy

Each label must use one of these values:

- `dead`: no in-repo evidence of usage and safe to score as dead.
- `alive`: concrete in-repo evidence of usage.
- `alive_dynamic`: concrete evidence of dynamic, framework, decorator, registry, config, or reflection-based usage.
- `uncertain_external`: public API or exported surface with no in-repo use, but external consumption cannot be ruled out. Do not score this as dead.
- `ignore_generated`: generated files, vendored code, or non-target artifacts. Excluded from scoring.

## Verification states

Each scored label must carry a verification state:

- `draft_import`: imported from an older benchmark or tool output. Not benchmark-ready.
- `single_review`: one reviewer attached evidence and a decision.
- `dual_review`: two reviewers independently reviewed the label and agreed.
- `adjudicated`: disagreement was resolved and recorded.

## Evidence types

A label is only benchmark-worthy once it has concrete evidence. Allowed evidence should be explicit, not hand-wavy:

- `call_site`
- `import_site`
- `test_usage`
- `decorator_registration`
- `registry_entry`
- `framework_entrypoint`
- `config_wiring`
- `cli_entrypoint`
- `package_export`
- `runtime_trace`
- `delete_and_test`
- `search_audit`
- `generated_file`

`search_audit` alone is not enough for `alive`; it is acceptable as part of a `dead` decision when combined with manual inspection.

For concrete decision rules and minimum evidence by label, follow `LABELING_GUIDE.md`. The validator now enforces the core parts of that guide for candidate and benchmark-ready data.

## Split policy

Benchmark splits should be assigned by repository, not by random symbol:

1. `dev`: public cases used during tool iteration.
2. `test`: public frozen holdout.
3. `hidden`: private holdout for internal or later paper evaluation.

Do not split one repository across `dev` and `test`. Repo-level leakage is too high for dead-code analysis.

In candidate and benchmark-ready manifests, every case should appear in exactly one split.

## Benchmark-release gates

Do not call the dataset benchmark-ready until all of these are true:

1. Every scored case is pinned to a repository URL, license, and commit SHA.
2. Every scored label has at least one evidence record.
3. Every scored `dead` label has `dual_review` or `adjudicated` status.
4. Every scored `alive_dynamic` label has concrete dynamic evidence, not speculation.
5. Every ambiguous public API case is marked `uncertain_external` or excluded.
6. `unreachable_control_flow` is scored separately from `real_unused_symbol`.
7. Splits are frozen and repo-disjoint.
8. Every candidate or benchmark-ready case has a corresponding `manual_reviews/<case-id>.md` audit log.
9. A dataset card exists and states intended use, limitations, and maintenance policy.

If any scored label remains `draft_import`, the dataset is still a draft.

## Manual labeling workflow

1. Freeze the target repository at a commit SHA.
2. Build the candidate pool from the union of tool outputs plus sampled negatives.
3. Apply the rubric in `LABELING_GUIDE.md` before assigning any scored label.
4. Attach one label per item.
5. Record exact evidence with file path and line numbers.
6. Write or update `manual_reviews/<case-id>.md` with commands, observations, and exclusions.
7. Have a second reviewer check every `dead` label and every disputed `alive_dynamic` label.
8. Run deletion validation when feasible for `dead` labels.
9. Record adjudication notes when reviewers disagree.
10. Run `python3 tools/validate_dataset.py --manifest manifest.json`.
11. Only then move the case from `draft` to `candidate` or `benchmark_ready`.

## Migration policy for legacy imported data

If older benchmark labels are imported into this format, they should enter as draft data:

- `EXPECTED_UNUSED` -> `dead`
- `ACTUALLY_USED` -> `alive`
- `DYNAMIC_FALSE_POSITIVES` -> `alive_dynamic`

But every migrated label is created with:

- empty evidence
- empty review history
- `verification_status = "draft_import"`
- case `benchmark_status = "draft"`

That is deliberate. It prevents accidental publication of the current benchmark as if it were already evidence-backed.

## Recommended v1 release scope

Start smaller than the full imported benchmark.

Recommended `v1.0` target:

1. 8 to 12 real repositories.
2. 150 to 250 scored `dead` labels.
3. 250 to 400 scored `alive` and `alive_dynamic` hard negatives.
4. 50 to 100 separate `unreachable_control_flow` items.
5. 3 to 5 `zero_dead_precision` cases.

The rest of the imported benchmark can remain in `draft`.

## Scoring

The standalone dataset now includes a simple scorer:

```bash
python3 tools/score_predictions.py \
  --manifest manifest.json \
  --predictions tools/predictions.example.json \
  --split all \
  --format text
```

Prediction files should use the shape in `tools/predictions.example.json`:

```json
{
  "predicted_dead": {
    "requests": [],
    "httpx": [],
    "tqdm": [],
    "click": [],
    "flask": [],
    "rich": []
  }
}
```

Scoring rules:

1. only `scored: true` labels participate in headline metrics
2. `dead` is the positive class
3. scored `alive` and `alive_dynamic` labels act as negatives
4. `uncertain_external` and `ignore_generated` labels are ignored in the metric totals
5. predictions on ignored or unknown symbols are reported separately and not silently folded into headline scores
6. when multiple task tracks are selected, per-track metrics should be reported alongside any aggregate metric
