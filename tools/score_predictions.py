#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _safe_div(num: int, den: int) -> float | None:
    if den == 0:
        return None
    return num / den


def _f1(precision: float | None, recall: float | None) -> float | None:
    if precision is None or recall is None or precision + recall == 0:
        return None
    return 2 * precision * recall / (precision + recall)


def _format_metric(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.4f}"


def _selected_case_ids(manifest: dict, split: str) -> list[str]:
    if split == "all":
        return [case["id"] for case in manifest["cases"]]
    if split not in manifest["splits"]:
        raise ValueError(f"unknown split {split!r}")
    return list(manifest["splits"][split])


def _build_case_index(root: Path, manifest: dict) -> dict[str, dict]:
    case_index: dict[str, dict] = {}
    for case_entry in manifest["cases"]:
        case_path = root / case_entry["path"]
        case_index[case_entry["id"]] = _load_json(case_path)
    return case_index


def _empty_totals() -> dict[str, int]:
    return {
        "tp": 0,
        "fp": 0,
        "fn": 0,
        "tn": 0,
        "ignored_unscored_predictions": 0,
        "unknown_symbol_predictions": 0,
        "cases": 0,
        "scored_labels": 0,
    }


def _finalize_totals(totals: dict[str, int]) -> dict[str, float | int | None]:
    precision = _safe_div(totals["tp"], totals["tp"] + totals["fp"])
    recall = _safe_div(totals["tp"], totals["tp"] + totals["fn"])
    f1 = _f1(precision, recall)
    false_positive_rate = _safe_div(totals["fp"], totals["fp"] + totals["tn"])
    return {
        **totals,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "false_positive_rate": false_positive_rate,
    }


def score_predictions(
    manifest_path: Path, predictions_path: Path, split: str, track: str | None = None
) -> dict:
    manifest = _load_json(manifest_path)
    root = manifest_path.parent
    case_index = _build_case_index(root, manifest)
    selected_ids = _selected_case_ids(manifest, split)
    predictions = _load_json(predictions_path).get("predicted_dead", {})
    if not isinstance(predictions, dict):
        raise ValueError("predictions file must contain a 'predicted_dead' object")

    unknown_cases = sorted(set(predictions) - set(case_index))
    per_case: dict[str, dict] = {}
    per_track: dict[str, dict[str, float | int | None]] = {}
    scored_case_ids: list[str] = []

    overall_totals = _empty_totals()
    track_totals: dict[str, dict[str, int]] = {}

    for case_id in selected_ids:
        case = case_index[case_id]
        if track is not None and case["task_track"] != track:
            continue
        scored_case_ids.append(case_id)
        label_index = {label["symbol_id"]: label for label in case["labels"]}
        scored_labels = {
            symbol_id: label
            for symbol_id, label in label_index.items()
            if label.get("scored")
        }
        positives = {
            symbol_id
            for symbol_id, label in scored_labels.items()
            if label["label"] == "dead"
        }
        negatives = set(scored_labels) - positives

        raw_predictions = predictions.get(case_id, [])
        if not isinstance(raw_predictions, list):
            raise ValueError(f"predicted_dead[{case_id!r}] must be a list")
        predicted = set(raw_predictions)
        scored_predicted = predicted & set(scored_labels)
        ignored_unscored = predicted & (set(label_index) - set(scored_labels))
        unknown_symbols = predicted - set(label_index)

        tp = len(scored_predicted & positives)
        fp = len(scored_predicted & negatives)
        fn = len(positives - scored_predicted)
        tn = len(negatives - scored_predicted)

        precision = _safe_div(tp, tp + fp)
        recall = _safe_div(tp, tp + fn)
        f1 = _f1(precision, recall)
        false_positive_rate = _safe_div(fp, len(negatives))

        per_case[case_id] = {
            "task_track": case["task_track"],
            "benchmark_status": case["benchmark_status"],
            "scored_labels": len(scored_labels),
            "scored_dead": len(positives),
            "scored_non_dead": len(negatives),
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "tn": tn,
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "false_positive_rate": false_positive_rate,
            "ignored_unscored_predictions": sorted(ignored_unscored),
            "unknown_symbol_predictions": sorted(unknown_symbols),
        }

        overall_totals["tp"] += tp
        overall_totals["fp"] += fp
        overall_totals["fn"] += fn
        overall_totals["tn"] += tn
        overall_totals["ignored_unscored_predictions"] += len(ignored_unscored)
        overall_totals["unknown_symbol_predictions"] += len(unknown_symbols)
        overall_totals["cases"] += 1
        overall_totals["scored_labels"] += len(scored_labels)

        track_bucket = track_totals.setdefault(case["task_track"], _empty_totals())
        track_bucket["tp"] += tp
        track_bucket["fp"] += fp
        track_bucket["fn"] += fn
        track_bucket["tn"] += tn
        track_bucket["ignored_unscored_predictions"] += len(ignored_unscored)
        track_bucket["unknown_symbol_predictions"] += len(unknown_symbols)
        track_bucket["cases"] += 1
        track_bucket["scored_labels"] += len(scored_labels)

    for track_name, totals in sorted(track_totals.items()):
        per_track[track_name] = _finalize_totals(totals)

    return {
        "dataset_id": manifest["dataset_id"],
        "release_stage": manifest["release_stage"],
        "split": split,
        "track": track,
        "selected_cases": scored_case_ids,
        "unknown_case_predictions": unknown_cases,
        "micro": _finalize_totals(overall_totals),
        "per_track": per_track,
        "per_case": per_case,
    }


def _print_text(result: dict) -> None:
    print(f"Dataset: {result['dataset_id']} ({result['release_stage']})")
    print(f"Split: {result['split']}")
    if result.get("track") is not None:
        print(f"Track filter: {result['track']}")
    print(f"Cases: {', '.join(result['selected_cases'])}")
    if result["unknown_case_predictions"]:
        print(f"Unknown case ids in predictions: {', '.join(result['unknown_case_predictions'])}")
    print()
    print("Micro")
    micro = result["micro"]
    print(
        "  "
        f"TP={micro['tp']} FP={micro['fp']} FN={micro['fn']} TN={micro['tn']} "
        f"precision={_format_metric(micro['precision'])} "
        f"recall={_format_metric(micro['recall'])} "
        f"f1={_format_metric(micro['f1'])} "
        f"fpr={_format_metric(micro['false_positive_rate'])}"
    )
    print(
        "  "
        f"ignored_unscored_predictions={micro['ignored_unscored_predictions']} "
        f"unknown_symbol_predictions={micro['unknown_symbol_predictions']}"
    )
    if result["per_track"]:
        print()
        print("Per track")
        for track_name, track in result["per_track"].items():
            print(
                "  "
                f"{track_name}: "
                f"TP={track['tp']} FP={track['fp']} FN={track['fn']} TN={track['tn']} "
                f"precision={_format_metric(track['precision'])} "
                f"recall={_format_metric(track['recall'])} "
                f"f1={_format_metric(track['f1'])} "
                f"fpr={_format_metric(track['false_positive_rate'])}"
            )
            print(
                "    "
                f"cases={track['cases']} scored_labels={track['scored_labels']} "
                f"ignored_unscored_predictions={track['ignored_unscored_predictions']} "
                f"unknown_symbol_predictions={track['unknown_symbol_predictions']}"
            )
    print()
    print("Per case")
    for case_id in result["selected_cases"]:
        case = result["per_case"][case_id]
        print(
            "  "
            f"{case_id}: track={case['task_track']} "
            f"TP={case['tp']} FP={case['fp']} FN={case['fn']} TN={case['tn']} "
            f"precision={_format_metric(case['precision'])} "
            f"recall={_format_metric(case['recall'])} "
            f"f1={_format_metric(case['f1'])} "
            f"fpr={_format_metric(case['false_positive_rate'])}"
        )
        if case["ignored_unscored_predictions"]:
            print(f"    ignored_unscored: {case['ignored_unscored_predictions']}")
        if case["unknown_symbol_predictions"]:
            print(f"    unknown_symbols: {case['unknown_symbol_predictions']}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Score dead-code benchmark predictions.")
    parser.add_argument(
        "--manifest",
        default="manifest.json",
        help="Path to the benchmark manifest.",
    )
    parser.add_argument(
        "--predictions",
        required=True,
        help="Path to a JSON file containing predicted dead symbol ids by case.",
    )
    parser.add_argument(
        "--split",
        default="all",
        choices=["all", "dev", "test", "hidden"],
        help="Which split to score.",
    )
    parser.add_argument(
        "--track",
        default=None,
        help="Optional task-track filter, e.g. real_unused_symbol or zero_dead_precision.",
    )
    parser.add_argument(
        "--format",
        default="text",
        choices=["text", "json"],
        help="Output format.",
    )
    args = parser.parse_args()

    result = score_predictions(
        Path(args.manifest).resolve(),
        Path(args.predictions).resolve(),
        args.split,
        args.track,
    )
    if args.format == "json":
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        _print_text(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
