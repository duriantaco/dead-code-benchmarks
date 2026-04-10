# Dead Code Labeling Guide

Use this guide when adding or reviewing labels. The goal is to keep the dataset conservative, reproducible, and defensible under audit.

## Decision Order

Apply labels in this order:

1. `ignore_generated`
2. `alive`
3. `alive_dynamic`
4. `uncertain_external`
5. `dead`

This ordering is deliberate. A label should be marked `dead` only after generated artifacts, concrete liveness, framework-driven liveness, and plausible external-consumer ambiguity have all been ruled out.

## Label Rules

### `dead`

Use `dead` only when all of the following are true:

- There is no concrete in-repo call, import, read, registration, or framework usage on the pinned commit.
- Repo-wide search and manual inspection were completed.
- The symbol is not a public or compatibility surface whose external use remains plausible.
- Runtime deletion validation was performed, or the case notes explicitly explain why runtime validation was infeasible.

Minimum evidence for a scored `dead` label:

- `search_audit`
- `delete_and_test`, or a `runtime_validation_infeasible` tag plus explanatory notes

### `alive`

Use `alive` when there is direct in-repo evidence that the symbol is exercised or depended on.

Good evidence includes:

- `call_site`
- `import_site`
- `test_usage`
- `package_export` when combined with clear in-repo reachability or runtime use
- `runtime_trace`
- `cli_entrypoint`

Do not use `alive` based only on guesswork, naming similarity, or broad search results without a concrete site.

### `alive_dynamic`

Use `alive_dynamic` when the symbol is live through framework behavior, registration, decorators, config wiring, autouse fixtures, or similar non-obvious runtime mechanisms.

Minimum evidence for a scored `alive_dynamic` label should include at least one of:

- `framework_entrypoint`
- `registry_entry`
- `decorator_registration`
- `config_wiring`
- `runtime_trace`

Auxiliary evidence such as `test_usage` or `call_site` is useful, but it does not replace the need for dynamic evidence.

### `uncertain_external`

Use `uncertain_external` when there is no convincing in-repo use, but the symbol remains externally reachable enough that scoring it as `dead` would be speculative.

Typical examples:

- exported public API helpers
- backwards-compatibility shims
- deprecated but still externally reachable methods

`uncertain_external` labels are excluded from scoring.

### `ignore_generated`

Use `ignore_generated` for generated, vendored, or otherwise out-of-scope artifacts. These labels must include `generated_file` evidence and are excluded from scoring.

## Review Rules

- Every scored label needs at least one review matching the final label.
- `dual_review` requires two reviews matching the final label.
- `adjudicated` requires at least two reviews with a recorded disagreement and a final outcome.
- If any scored label remains `draft_import`, the dataset is still `draft`.

## Case Rules

- `real_unused_symbol` cases should contain both scored `dead` labels and scored non-dead labels.
- `zero_dead_precision` cases should contain scored `alive` and/or `alive_dynamic` labels only.
- Candidate and benchmark-ready cases must have a corresponding `manual_reviews/<case-id>.md` audit log.
- Every case in a candidate or benchmark-ready manifest must appear in exactly one split.

## Conservative Tiebreakers

When evidence is weak or ambiguous:

- prefer `uncertain_external` over speculative `dead`
- prefer `alive_dynamic` over `dead` when framework wiring is plausible and supported
- exclude the label rather than overclaim gold truth

False confidence is worse than lower coverage.
