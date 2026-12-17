#!/usr/bin/env python3
"""EXP-005.11 Gate 0 — read-only provenance and metric arithmetic audit.

Reads only the explicitly named EXP-005.9 / EXP-005.10A artifacts.
Does not load model weights, run inference/training, enumerate dataset folders,
or access the TEST split. Prints a JSON report to stdout; writes no files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

EXPECTED = {
    "checkpoint": "642a4cd8ce775112cc237901a533c087c782280e2bafa4dd8c85c63bf8107352",
    "exp005_9_report": "3e73e5f1f9bbc0ca5efeca93fb2f0c3c9261162ae3ac29b72c58ccfa837a1559",
    "exp005_10a_report": "388b68b6516c3329f2ba9ad9f3479bb640f13781e6fd5d15703587bbeb320fa3",
    "exp005_10a_csv": "834750a0d5cf09bd14cae5798a5aec5b47c241b449b1975de181e532a424c030",
}

MATRIX = [
    [8538751, 38149, 42956, 14124, 3996, 14632],
    [18204, 229959, 16139, 1822, 268, 405],
    [15636, 8029, 287690, 1257, 4064, 10057],
    [9162, 997, 1256, 22487, 444, 5107],
    [1433, 238, 10771, 336, 17948, 4678],
    [10013, 1429, 9692, 4827, 1869, 11175],
]
CLASSES = [
    "background", "maize", "amaranth",
    "barnyard_grass", "quickweed", "weed_other",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def inspect_artifact(root: Path, relative: str, expected: str) -> dict:
    path = root / relative
    result = {"path": str(path), "exists": path.is_file(), "expected_sha256": expected}
    if path.is_file():
        actual = sha256_file(path)
        result.update(sha256=actual, sha256_match=(actual == expected), bytes=path.stat().st_size)
    else:
        result.update(sha256=None, sha256_match=False)
    return result


def matrix_metrics(matrix: list[list[int]]) -> dict:
    n = len(matrix)
    if n == 0 or any(len(row) != n for row in matrix):
        raise ValueError("Confusion matrix must be non-empty and square.")
    if any(not isinstance(v, int) or v < 0 for row in matrix for v in row):
        raise ValueError("Confusion matrix must contain non-negative integers.")

    row_totals = [sum(row) for row in matrix]
    col_totals = [sum(matrix[r][c] for r in range(n)) for c in range(n)]
    total = sum(row_totals)
    per_class = {}
    for i, name in enumerate(CLASSES):
        tp = matrix[i][i]
        denom = row_totals[i] + col_totals[i] - tp
        per_class[name] = {
            "gt_pixels": row_totals[i],
            "predicted_pixels": col_totals[i],
            "true_positive": tp,
            "iou": (tp / denom) if denom else None,
            "precision": (tp / col_totals[i]) if col_totals[i] else None,
            "recall": (tp / row_totals[i]) if row_totals[i] else None,
        }
    fg_ious = [per_class[name]["iou"] for name in CLASSES[1:]]
    return {
        "class_order": CLASSES,
        "row_totals": row_totals,
        "column_totals": col_totals,
        "total_pixels": total,
        "foreground_miou": sum(fg_ious) / len(fg_ious),
        "per_class": per_class,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--csv",
        default="/content/drive/MyDrive/ArqTechLabs/Agri-Intelligence/EXP-005/EXP-005.10A/20261217T190234Z/reports/per_class_metrics.csv",
        help="Exact per-class metrics CSV path verified during Gate 0 follow-up.",
    )
    parser.add_argument(
        "--root",
        default="/content/drive/MyDrive/ArqTechLabs/Agri-Intelligence",
        help="Agri-Intelligence Drive root; no directory scan is performed.",
    )
    args = parser.parse_args()
    root = Path(args.root)

    artifacts = {
        "checkpoint": inspect_artifact(
            root,
            "EXP-005/EXP-005.9/20261217T184520Z/checkpoints/best_model.pt",
            EXPECTED["checkpoint"],
        ),
        "exp005_9_report": inspect_artifact(
            root,
            "EXP-005/EXP-005.9/20261217T184520Z/reports/EXP-005.9-REPORT.json",
            EXPECTED["exp005_9_report"],
        ),
        "exp005_10a_report": inspect_artifact(
            root,
            "EXP-005/EXP-005.10A/20261217T190234Z/reports/EXP-005.10A-REPORT.json",
            EXPECTED["exp005_10a_report"],
        ),
    }

    if args.csv:
        csv_path = Path(args.csv)
        artifacts["exp005_10a_csv"] = {
            "path": str(csv_path),
            "exists": csv_path.is_file(),
            "expected_sha256": EXPECTED["exp005_10a_csv"],
        }
        if csv_path.is_file():
            actual = sha256_file(csv_path)
            artifacts["exp005_10a_csv"].update(
                sha256=actual,
                sha256_match=(actual == EXPECTED["exp005_10a_csv"]),
                bytes=csv_path.stat().st_size,
            )
        else:
            artifacts["exp005_10a_csv"].update(sha256=None, sha256_match=False)
    else:
        artifacts["exp005_10a_csv"] = {
            "checked": False,
            "reason": "Exact CSV path was not established; pass --csv with the verified path.",
            "expected_sha256": EXPECTED["exp005_10a_csv"],
        }

    # Read JSON report metadata only if present and hash-matched; never load weights.
    report_summaries = {}
    for key in ("exp005_9_report", "exp005_10a_report"):
        item = artifacts[key]
        if item.get("sha256_match"):
            report_path = Path(item["path"])
            try:
                data = json.loads(report_path.read_text(encoding="utf-8"))
                report_summaries[key] = {
                    "top_level_keys": sorted(data.keys()) if isinstance(data, dict) else None,
                    "json_parse_ok": True,
                }
            except Exception as exc:
                report_summaries[key] = {
                    "json_parse_ok": False,
                    "error": f"{type(exc).__name__}: {exc}",
                }
        else:
            report_summaries[key] = {"json_parse_ok": None, "reason": "hash not verified"}

    matrix = matrix_metrics(MATRIX)
    result = {
        "experiment": "EXP-005.11 Gate 0",
        "status": "READ_ONLY_AUDIT",
        "test_split_accessed": False,
        "model_weights_loaded": False,
        "training_or_inference_run": False,
        "dataset_directories_enumerated": False,
        "files_written": False,
        "artifact_checks": artifacts,
        "report_json_checks": report_summaries,
        "confusion_matrix_audit": matrix,
        "scope_arithmetic": {
            "train_plus_validation_scenes": 130,
            "validation_scenes": 26,
            "pixels_per_scene_assumed_from_record": 360000,
            "reported_train_plus_validation_pixels": 46800000,
            "validation_matrix_pixels": matrix["total_pixels"],
            "expected_validation_pixels_if_360000_per_scene": 26 * 360000,
            "pixel_scope_arithmetic_matches": (
                matrix["total_pixels"] == 26 * 360000
                and 130 * 360000 == 46800000
            ),
            "note": "Arithmetic consistency only; evaluation masks and implementation still require source-level verification.",
        },
        "validation_miou_comparison": {
            "exp005_9_reported": 0.467917,
            "exp005_10a_matrix_recomputed": matrix["foreground_miou"],
            "difference_percentage_points": abs(0.467917 - matrix["foreground_miou"]) * 100,
            "note": "Do not overwrite either historical metric; trace aggregation/protocol difference.",
        },
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
