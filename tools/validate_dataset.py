#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import date
import json
import re
from pathlib import Path


VALID_RELEASE_STAGES = {"draft", "candidate", "benchmark_ready"}
VALID_BENCHMARK_STATUSES = {"draft", "candidate", "benchmark_ready"}
VALID_TRACKS = {
    "real_unused_symbol",
    "dynamic_alive_trap",
    "unreachable_control_flow",
    "zero_dead_precision",
    "synthetic_stress",
}
VALID_LANGUAGES = {"python", "typescript", "go", "polyglot"}
VALID_LABELS = {
    "dead",
    "alive",
    "alive_dynamic",
    "uncertain_external",
    "ignore_generated",
}
VALID_KINDS = {
    "symbol",
    "function",
    "method",
    "class",
    "variable",
    "import",
    "file",
    "module",
    "branch",
    "block",
    "statement",
}
VALID_VERIFICATION = {
    "draft_import",
    "single_review",
    "dual_review",
    "adjudicated",
}
VALID_EVIDENCE_TYPES = {
    "call_site",
    "import_site",
    "test_usage",
    "decorator_registration",
    "registry_entry",
    "framework_entrypoint",
    "config_wiring",
    "cli_entrypoint",
    "package_export",
    "runtime_trace",
    "delete_and_test",
    "search_audit",
    "generated_file",
}
VALID_PROVENANCE = {"manual_review", "tool_output", "runtime_validation"}
EXPECTED_SPLITS = ("dev", "test", "hidden")
ALIVE_EVIDENCE_TYPES = {
    "call_site",
    "import_site",
    "test_usage",
    "package_export",
    "runtime_trace",
    "cli_entrypoint",
}
ALIVE_DYNAMIC_EVIDENCE_TYPES = {
    "decorator_registration",
    "registry_entry",
    "framework_entrypoint",
    "config_wiring",
    "runtime_trace",
}
STATUS_RANK = {"draft": 0, "candidate": 1, "benchmark_ready": 2}
COMMIT_RE = re.compile(r"^[0-9a-f]{7,40}$")


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _err(errors: list[str], message: str) -> None:
    errors.append(message)


def _is_non_empty_string(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_relative_path(value: object) -> bool:
    return _is_non_empty_string(value) and not Path(value).is_absolute()


def _validate_line_range(
    errors: list[str],
    location: str,
    payload: dict,
    start_key: str = "start_line",
    end_key: str = "end_line",
) -> None:
    start_line = payload.get(start_key)
    end_line = payload.get(end_key)
    if start_line is not None and (not isinstance(start_line, int) or start_line < 1):
        _err(errors, f"{location}: {start_key} must be a positive integer")
    if end_line is not None and (not isinstance(end_line, int) or end_line < 1):
        _err(errors, f"{location}: {end_key} must be a positive integer")
    if (
        isinstance(start_line, int)
        and isinstance(end_line, int)
        and end_line < start_line
    ):
        _err(errors, f"{location}: {end_key} must be greater than or equal to {start_key}")


def _validate_review_date(errors: list[str], location: str, value: object) -> None:
    if not _is_non_empty_string(value):
        _err(errors, f"{location}: date must be a non-empty ISO date string")
        return
    try:
        date.fromisoformat(value)
    except ValueError:
        _err(errors, f"{location}: date must be a valid ISO date")


def _validate_splits(manifest_path: Path, manifest: dict, known_case_ids: set[str], errors: list[str]) -> None:
    splits = manifest.get("splits")
    if not isinstance(splits, dict):
        _err(errors, f"{manifest_path}: splits must be an object with dev/test/hidden lists")
        return

    extra_splits = sorted(set(splits) - set(EXPECTED_SPLITS))
    for split_name in extra_splits:
        _err(errors, f"{manifest_path}: unknown split {split_name!r}")

    assignments = {case_id: [] for case_id in known_case_ids}
    for split_name in EXPECTED_SPLITS:
        values = splits.get(split_name)
        if not isinstance(values, list):
            _err(errors, f"{manifest_path}: splits.{split_name} must be a list")
            continue
        seen_in_split: set[str] = set()
        for case_id in values:
            if not _is_non_empty_string(case_id):
                _err(errors, f"{manifest_path}: splits.{split_name} entries must be non-empty strings")
                continue
            if case_id in seen_in_split:
                _err(errors, f"{manifest_path}: case {case_id} appears multiple times in split {split_name}")
            seen_in_split.add(case_id)
            if case_id not in known_case_ids:
                _err(errors, f"{manifest_path}: split {split_name} references unknown case {case_id}")
                continue
            assignments[case_id].append(split_name)

    if manifest.get("release_stage") in {"candidate", "benchmark_ready"}:
        for case_id, assigned_splits in sorted(assignments.items()):
            if not assigned_splits:
                _err(errors, f"{manifest_path}: case {case_id} must be assigned to exactly one split")
            elif len(assigned_splits) > 1:
                joined = ", ".join(sorted(assigned_splits))
                _err(errors, f"{manifest_path}: case {case_id} appears in multiple splits: {joined}")


def _validate_manifest_metadata(manifest_path: Path, manifest: dict, errors: list[str]) -> None:
    task_tracks = manifest.get("task_tracks")
    if not isinstance(task_tracks, list) or not task_tracks:
        _err(errors, f"{manifest_path}: task_tracks must be a non-empty list")
        return
    seen_tracks: set[str] = set()
    for track in task_tracks:
        if track not in VALID_TRACKS:
            _err(errors, f"{manifest_path}: invalid task track {track!r}")
            continue
        if track in seen_tracks:
            _err(errors, f"{manifest_path}: duplicate task track {track}")
        seen_tracks.add(track)


def _validate_reviews(
    case_path: Path,
    symbol_id: str,
    reviews: object,
    decision: str | None,
    verification_status: str | None,
    scored: bool,
    errors: list[str],
) -> tuple[int, int]:
    if not isinstance(reviews, list):
        _err(errors, f"{case_path}: {symbol_id} reviews must be a list")
        return 0, 0

    valid_reviews = 0
    matching_reviews = 0
    distinct_decisions: set[str] = set()
    for index, review in enumerate(reviews):
        location = f"{case_path}: {symbol_id} review[{index}]"
        if not isinstance(review, dict):
            _err(errors, f"{location} must be an object")
            continue
        reviewer = review.get("reviewer")
        if not _is_non_empty_string(reviewer):
            _err(errors, f"{location}: reviewer must be a non-empty string")
        review_decision = review.get("decision")
        if review_decision not in VALID_LABELS:
            _err(errors, f"{location}: invalid decision {review_decision!r}")
        else:
            valid_reviews += 1
            distinct_decisions.add(review_decision)
            if review_decision == decision:
                matching_reviews += 1
        _validate_review_date(errors, location, review.get("date"))
        notes = review.get("notes")
        if notes is not None and not isinstance(notes, str):
            _err(errors, f"{location}: notes must be a string when present")

    if scored and valid_reviews == 0:
        _err(errors, f"{case_path}: scored label {symbol_id} must include at least one valid review")
    if scored and matching_reviews == 0:
        _err(errors, f"{case_path}: scored label {symbol_id} must have a review matching the final label")
    if verification_status == "dual_review" and matching_reviews < 2:
        _err(errors, f"{case_path}: dual_review label {symbol_id} needs two reviews matching the final label")
    if verification_status == "adjudicated":
        if valid_reviews < 2:
            _err(errors, f"{case_path}: adjudicated label {symbol_id} needs at least two valid reviews")
        if len(distinct_decisions) < 2:
            _err(errors, f"{case_path}: adjudicated label {symbol_id} must record at least one disagreement")
        if matching_reviews == 0:
            _err(errors, f"{case_path}: adjudicated label {symbol_id} must preserve a review for the final label")
    return valid_reviews, matching_reviews


def _validate_evidence(
    case_path: Path,
    symbol_id: str,
    evidence: object,
    errors: list[str],
) -> set[str]:
    if not isinstance(evidence, list):
        _err(errors, f"{case_path}: {symbol_id} evidence must be a list")
        return set()

    evidence_types: set[str] = set()
    for index, item in enumerate(evidence):
        location = f"{case_path}: {symbol_id} evidence[{index}]"
        if not isinstance(item, dict):
            _err(errors, f"{location} must be an object")
            continue
        evidence_type = item.get("type")
        if evidence_type not in VALID_EVIDENCE_TYPES:
            _err(errors, f"{location}: invalid evidence type {evidence_type!r}")
        else:
            evidence_types.add(evidence_type)
        if not _is_relative_path(item.get("path")):
            _err(errors, f"{location}: path must be a non-empty relative path")
        if not _is_non_empty_string(item.get("explanation")):
            _err(errors, f"{location}: explanation must be a non-empty string")
        provenance = item.get("provenance")
        if provenance not in VALID_PROVENANCE:
            _err(errors, f"{location}: invalid provenance {provenance!r}")
        _validate_line_range(errors, location, item)
    return evidence_types


def _validate_label(
    case_path: Path,
    label: dict,
    benchmark_status: str | None,
    release_stage: str | None,
    errors: list[str],
) -> tuple[bool, str | None]:
    symbol_id = label.get("symbol_id")
    if not _is_non_empty_string(symbol_id):
        _err(errors, f"{case_path}: each label needs a non-empty symbol_id")
        return False, None

    if not _is_relative_path(label.get("path")):
        _err(errors, f"{case_path}: {symbol_id} path must be a non-empty relative path")

    kind = label.get("kind")
    if kind not in VALID_KINDS:
        _err(errors, f"{case_path}: {symbol_id} has invalid kind {kind!r}")

    name = label.get("name")
    if name is not None and not isinstance(name, str):
        _err(errors, f"{case_path}: {symbol_id} name must be a string when present")

    _validate_line_range(errors, f"{case_path}: {symbol_id}", label)

    decision = label.get("label")
    if decision not in VALID_LABELS:
        _err(errors, f"{case_path}: {symbol_id} has invalid label {decision!r}")

    scored_value = label.get("scored")
    if not isinstance(scored_value, bool):
        _err(errors, f"{case_path}: {symbol_id} scored must be a boolean")
    scored = bool(scored_value)

    verification_status = label.get("verification_status")
    if verification_status not in VALID_VERIFICATION:
        _err(
            errors,
            f"{case_path}: {symbol_id} has invalid verification_status {verification_status!r}",
        )

    tags = label.get("tags", [])
    if not isinstance(tags, list) or any(not _is_non_empty_string(tag) for tag in tags):
        _err(errors, f"{case_path}: {symbol_id} tags must be a list of non-empty strings")
        normalized_tags: set[str] = set()
    else:
        normalized_tags = set(tags)

    notes = label.get("notes")
    if notes is not None and not isinstance(notes, str):
        _err(errors, f"{case_path}: {symbol_id} notes must be a string when present")
        notes_text = ""
    else:
        notes_text = notes or ""

    evidence_types = _validate_evidence(case_path, symbol_id, label.get("evidence"), errors)
    reviews = label.get("reviews")
    _validate_reviews(
        case_path,
        symbol_id,
        reviews,
        decision if decision in VALID_LABELS else None,
        verification_status if verification_status in VALID_VERIFICATION else None,
        scored,
        errors,
    )

    if scored and not evidence_types:
        _err(errors, f"{case_path}: scored label {symbol_id} must include at least one valid evidence record")

    if scored and decision in {"uncertain_external", "ignore_generated"}:
        _err(errors, f"{case_path}: excluded label {symbol_id} cannot be scored")

    if decision == "dead" and scored:
        if "search_audit" not in evidence_types:
            _err(errors, f"{case_path}: dead label {symbol_id} must include search_audit evidence")
        if "delete_and_test" not in evidence_types:
            if "runtime_validation_infeasible" not in normalized_tags or not notes_text.strip():
                _err(
                    errors,
                    f"{case_path}: dead label {symbol_id} needs delete_and_test evidence or a runtime_validation_infeasible tag with explanatory notes",
                )

    if decision == "alive" and scored and evidence_types.isdisjoint(ALIVE_EVIDENCE_TYPES):
        _err(
            errors,
            f"{case_path}: alive label {symbol_id} must include direct liveness evidence such as call_site, import_site, test_usage, package_export, runtime_trace, or cli_entrypoint",
        )

    if decision == "alive_dynamic" and scored and evidence_types.isdisjoint(ALIVE_DYNAMIC_EVIDENCE_TYPES):
        _err(
            errors,
            f"{case_path}: alive_dynamic label {symbol_id} must include dynamic evidence such as framework_entrypoint, registry_entry, config_wiring, decorator_registration, or runtime_trace",
        )

    if decision == "ignore_generated" and "generated_file" not in evidence_types:
        _err(errors, f"{case_path}: ignore_generated label {symbol_id} must include generated_file evidence")

    if scored and verification_status == "draft_import" and release_stage != "draft":
        _err(errors, f"{case_path}: scored draft_import label {symbol_id} is only allowed in a draft dataset")

    if scored and benchmark_status in {"candidate", "benchmark_ready"} and verification_status == "draft_import":
        _err(errors, f"{case_path}: candidate/benchmark_ready label {symbol_id} cannot remain draft_import")

    if benchmark_status == "benchmark_ready":
        if verification_status not in {"dual_review", "adjudicated"}:
            _err(
                errors,
                f"{case_path}: benchmark_ready label {symbol_id} must be dual_review or adjudicated",
            )
        if decision == "dead" and verification_status not in {"dual_review", "adjudicated"}:
            _err(
                errors,
                f"{case_path}: benchmark_ready dead label {symbol_id} needs dual review or adjudication",
            )

    return scored, decision


def validate_dataset(manifest_path: Path) -> list[str]:
    errors: list[str] = []
    manifest = _load_json(manifest_path)
    if manifest.get("version") != 1:
        _err(errors, f"{manifest_path}: version must be 1")

    release_stage = manifest.get("release_stage")
    if release_stage not in VALID_RELEASE_STAGES:
        _err(errors, f"{manifest_path}: invalid release_stage {release_stage!r}")

    _validate_manifest_metadata(manifest_path, manifest, errors)

    cases = manifest.get("cases")
    if not isinstance(cases, list) or not cases:
        _err(errors, f"{manifest_path}: cases must be a non-empty list")
        return errors

    manifest_dir = manifest_path.parent
    seen_ids: set[str] = set()
    declared_tracks = {
        track for track in manifest.get("task_tracks", []) if track in VALID_TRACKS
    }

    for entry in cases:
        case_id = entry.get("id")
        if not isinstance(case_id, str) or not case_id:
            _err(errors, f"{manifest_path}: each manifest case needs a non-empty id")
            continue
        if case_id in seen_ids:
            _err(errors, f"{manifest_path}: duplicate case id {case_id}")
        seen_ids.add(case_id)

    if seen_ids:
        _validate_splits(manifest_path, manifest, seen_ids, errors)

    for entry in cases:
        case_id = entry.get("id")
        if not isinstance(case_id, str) or not case_id:
            continue

        entry_track = entry.get("task_track")
        if entry_track not in VALID_TRACKS:
            _err(errors, f"{manifest_path}: case {case_id} has invalid task_track {entry_track!r}")
        elif entry_track not in declared_tracks:
            _err(errors, f"{manifest_path}: case {case_id} uses undeclared task_track {entry_track!r}")

        entry_language = entry.get("language")
        if entry_language not in VALID_LANGUAGES:
            _err(errors, f"{manifest_path}: case {case_id} has invalid language {entry_language!r}")

        entry_status = entry.get("benchmark_status")
        if entry_status not in VALID_BENCHMARK_STATUSES:
            _err(errors, f"{manifest_path}: case {case_id} has invalid benchmark_status {entry_status!r}")
        if (
            release_stage == "candidate"
            and entry_status == "draft"
        ):
            _err(errors, f"{manifest_path}: candidate dataset cannot include draft case {case_id}")

        rel_path = entry.get("path")
        if not _is_relative_path(rel_path):
            _err(errors, f"{manifest_path}: case {case_id} is missing path")
            continue
        case_path = (manifest_dir / rel_path).resolve()
        try:
            case_path.relative_to(manifest_dir.resolve())
        except ValueError:
            _err(errors, f"{manifest_path}: case {case_id} path must stay inside the dataset repo")
            continue
        if not case_path.exists():
            _err(errors, f"{manifest_path}: case {case_id} path does not exist: {case_path}")
            continue

        case_data = _load_json(case_path)
        if case_data.get("version") != 1:
            _err(errors, f"{case_path}: version must be 1")
        if case_data.get("id") != case_id:
            _err(errors, f"{case_path}: id does not match manifest id {case_id}")

        benchmark_status = case_data.get("benchmark_status")
        if benchmark_status not in VALID_BENCHMARK_STATUSES:
            _err(errors, f"{case_path}: invalid benchmark_status {benchmark_status!r}")
        if benchmark_status != entry_status:
            _err(errors, f"{case_path}: benchmark_status does not match manifest entry for {case_id}")
        if case_data.get("task_track") != entry_track:
            _err(errors, f"{case_path}: task_track does not match manifest entry for {case_id}")
        if case_data.get("language") != entry_language:
            _err(errors, f"{case_path}: language does not match manifest entry for {case_id}")

        source = case_data.get("source") or {}
        for field in ("repo", "repo_url", "commit", "license", "origin"):
            value = source.get(field)
            if not _is_non_empty_string(value):
                _err(errors, f"{case_path}: source.{field} must be a string")
        repo = source.get("repo")
        if _is_non_empty_string(repo) and "/" not in repo:
            _err(errors, f"{case_path}: source.repo should use owner/name format")
        repo_url = source.get("repo_url")
        if _is_non_empty_string(repo_url) and not repo_url.startswith("https://"):
            _err(errors, f"{case_path}: source.repo_url should start with https://")
        commit = source.get("commit")
        if benchmark_status in {"candidate", "benchmark_ready"} and not COMMIT_RE.fullmatch(commit or ""):
            _err(errors, f"{case_path}: candidate/benchmark_ready cases require a pinned hex commit SHA")
        if benchmark_status in {"candidate", "benchmark_ready"}:
            review_log = manifest_dir / "manual_reviews" / f"{case_id}.md"
            if not review_log.exists():
                _err(errors, f"{case_path}: candidate/benchmark_ready case is missing manual review log {review_log}")

        labels = case_data.get("labels")
        if not isinstance(labels, list) or not labels:
            _err(errors, f"{case_path}: labels must be a non-empty list")
            continue

        symbol_ids: set[str] = set()
        scored_labels = 0
        scored_dead = 0
        scored_non_dead = 0
        for label in labels:
            if not isinstance(label, dict):
                _err(errors, f"{case_path}: each label must be an object")
                continue
            symbol_id = label.get("symbol_id")
            if not isinstance(symbol_id, str) or not symbol_id:
                _err(errors, f"{case_path}: each label needs a non-empty symbol_id")
                continue
            if symbol_id in symbol_ids:
                _err(errors, f"{case_path}: duplicate symbol_id {symbol_id}")
            symbol_ids.add(symbol_id)

            scored, decision = _validate_label(
                case_path,
                label,
                benchmark_status,
                release_stage,
                errors,
            )
            if scored:
                scored_labels += 1
                if decision == "dead":
                    scored_dead += 1
                elif decision in {"alive", "alive_dynamic"}:
                    scored_non_dead += 1

        if benchmark_status in {"candidate", "benchmark_ready"} and scored_labels == 0:
            _err(errors, f"{case_path}: candidate/benchmark_ready case must include at least one scored label")

        task_track = case_data.get("task_track")
        if task_track == "real_unused_symbol" and benchmark_status in {"candidate", "benchmark_ready"}:
            if scored_dead == 0:
                _err(errors, f"{case_path}: real_unused_symbol case must include at least one scored dead label")
            if scored_non_dead == 0:
                _err(errors, f"{case_path}: real_unused_symbol case must include at least one scored non-dead label")
        if task_track == "zero_dead_precision":
            if scored_dead != 0:
                _err(errors, f"{case_path}: zero_dead_precision case cannot include scored dead labels")
            if scored_non_dead == 0:
                _err(errors, f"{case_path}: zero_dead_precision case must include at least one scored alive/alive_dynamic label")
        if task_track == "unreachable_control_flow":
            for label in labels:
                if not label.get("scored"):
                    continue
                if label.get("kind") not in {"branch", "block", "statement"}:
                    _err(
                        errors,
                        f"{case_path}: unreachable_control_flow labels must use branch/block/statement kinds",
                    )

        if release_stage == "benchmark_ready" and benchmark_status != "benchmark_ready":
            _err(
                errors,
                f"{manifest_path}: manifest is benchmark_ready but case {case_id} is {benchmark_status}",
            )

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate the standalone dead-code benchmark dataset.")
    parser.add_argument(
        "--manifest",
        default="manifest.json",
        help="Path to the dataset manifest.",
    )
    args = parser.parse_args()
    manifest_path = Path(args.manifest).resolve()
    errors = validate_dataset(manifest_path)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"Validated dead-code benchmark dataset: {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
