#!/usr/bin/env python3
"""EXP-005.12 metadata-only split-independence audit.

Reads the JSONL manifest as text and parses train/val records only.
Never resolves or opens raster/mask assets. TEST records are skipped before JSON parsing.
No training, inference, model loading, or source-data mutation.
"""
import csv
import hashlib
import json
import re
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/content/drive/MyDrive/ArqTechLabs/Agri-Intelligence")
MANIFEST = ROOT / "EXP-004/WEEDSGALORE_20261217T161451Z/adapter/EXP-004.5/scenes.jsonl"
EXP11_REPORT = ROOT / "EXP-005/EXP-005.11/20261217T194024Z/reports/EXP-005.11-REPORT.json"
OUT_BASE = ROOT / "EXP-005/EXP-005.12"
SPLITS = ("train", "val")

GEO_KEYS = re.compile(
    r"(lat|lon|long|coord|georef|crs|epsg|affine|transform|bbox|bound|polygon|"
    r"geometry|footprint|utm|easting|northing|field|plot|parcel|farm|flight|"
    r"campaign|mission|acquisition|capture|tile_id|row_id|col_id|origin_x|origin_y)",
    re.I,
)
BAND_SUFFIX = re.compile(r"_(B|G|R|NIR|RE)$", re.I)
DATE_TOKEN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def walk_metadata(value, prefix=""):
    """Collect only values under metadata-like keys; never interpret paths as files."""
    found = []
    if isinstance(value, dict):
        for key, child in value.items():
            name = f"{prefix}.{key}" if prefix else str(key)
            if GEO_KEYS.search(str(key)):
                found.append({"key": name, "value": child})
            found.extend(walk_metadata(child, name))
    elif isinstance(value, list):
        for i, child in enumerate(value):
            found.extend(walk_metadata(child, f"{prefix}[{i}]"))
    return found


def collect_paths(value, prefix=""):
    """Return manifest path strings only; no filesystem resolution or access."""
    out = []
    if isinstance(value, dict):
        for key, child in value.items():
            name = f"{prefix}.{key}" if prefix else str(key)
            out.extend(collect_paths(child, name))
    elif isinstance(value, list):
        for i, child in enumerate(value):
            out.extend(collect_paths(child, f"{prefix}[{i}]"))
    elif isinstance(value, str) and ("/" in value or "\\" in value):
        out.append({"field": prefix, "path": value})
    return out


def source_candidates(paths):
    candidates = set()
    for item in paths:
        name = Path(item["path"]).name
        stem = Path(name).stem
        stem = BAND_SUFFIX.sub("", stem)
        # This is a filename-derived candidate only, not a verified acquisition ID.
        if stem:
            candidates.add(stem)
    return sorted(candidates)


def metadata_fingerprint(value):
    try:
        return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    except TypeError:
        return repr(value)


def main():
    started = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = OUT_BASE / run_id
    reports = out / "reports"
    reports.mkdir(parents=True, exist_ok=False)

    if not MANIFEST.is_file():
        raise FileNotFoundError(f"Manifest not found: {MANIFEST}")
    manifest_sha = sha256(MANIFEST)

    exp11 = {}
    exp11_sha = None
    if EXP11_REPORT.is_file():
        exp11_sha = sha256(EXP11_REPORT)
        exp11 = json.loads(EXP11_REPORT.read_text(encoding="utf-8"))

    records, parse_errors, skipped = [], [], 0
    with MANIFEST.open("r", encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            match = re.search(r'"split"\s*:\s*"(train|val|test)"', line)
            if not match:
                parse_errors.append({"line": line_no, "reason": "split token not found"})
                continue
            split = match.group(1)
            if split == "test":
                skipped += 1
                continue
            if split not in SPLITS:
                continue
            try:
                obj = json.loads(line)
                if obj.get("split") != split:
                    raise ValueError("top-level split token mismatch")
                records.append(obj)
            except Exception as exc:
                parse_errors.append({"line": line_no, "reason": f"{type(exc).__name__}: {exc}"})

    counts = Counter(x.get("split") for x in records)
    rows, by_split, source_index = [], defaultdict(list), defaultdict(set)
    metadata_by_split = defaultdict(lambda: defaultdict(set))
    date_by_split = defaultdict(Counter)
    all_metadata_keys = set()

    for obj in records:
        split = obj["split"]
        sid = str(obj.get("scene_id", ""))
        date = str(obj.get("date", ""))
        paths = collect_paths({"bands": obj.get("bands"), "masks": obj.get("masks")})
        candidates = source_candidates(paths)
        geo = walk_metadata(obj)
        for entry in geo:
            all_metadata_keys.add(entry["key"])
            metadata_by_split[split][entry["key"]].add(metadata_fingerprint(entry["value"]))
        date_by_split[split][date] += 1
        for candidate in candidates:
            source_index[candidate].add(split)
        row = {
            "scene_id": sid,
            "split": split,
            "date": date,
            "path_reference_count": len(paths),
            "filename_source_candidates": "|".join(candidates),
            "metadata_candidate_keys": "|".join(sorted({x["key"] for x in geo})),
        }
        rows.append(row)
        by_split[split].append({"scene_id": sid, "date": date, "candidates": candidates, "geo": geo, "spatial_grid": obj.get("spatial_grid"), "zoom": obj.get("zoom")})

    ids = {s: [x["scene_id"] for x in by_split[s]] for s in SPLITS}
    duplicate_ids = {s: sorted(k for k, n in Counter(ids[s]).items() if n > 1) for s in SPLITS}
    cross_ids = sorted(set(ids["train"]) & set(ids["val"]))
    date_overlap = sorted(set(date_by_split["train"]) & set(date_by_split["val"]))
    shared_source_candidates = sorted(k for k, v in source_index.items() if v == set(SPLITS))

    # Metadata values are evidence only when the same key is populated in both splits.
    comparable_keys = sorted(
        key for key in all_metadata_keys
        if metadata_by_split["train"].get(key) and metadata_by_split["val"].get(key)
    )
    shared_metadata_values = {}
    for key in comparable_keys:
        shared = metadata_by_split["train"][key] & metadata_by_split["val"][key]
        if shared:
            shared_metadata_values[key] = {
                "shared_value_count": len(shared),
                "examples": [json.loads(x) for x in sorted(shared)[:10]],
            }

    # Generic spatial_grid configuration is reported separately; it is not a location.
    grid_values = {
        s: sorted({metadata_fingerprint(x.get("spatial_grid")) for x in by_split[s] if "spatial_grid" in x})
        for s in SPLITS
    }
    zoom_values = {
        s: sorted({metadata_fingerprint(x.get("zoom")) for x in by_split[s] if "zoom" in x})
        for s in SPLITS
    }

    report = {
        "experiment": "EXP-005.12",
        "run_id": run_id,
        "status": "METADATA_ONLY_READ_ONLY_AUDIT",
        "test_records_parsed": False,
        "test_assets_resolved_or_opened": False,
        "raster_or_mask_assets_opened": False,
        "asset_paths_resolved": False,
        "model_weights_loaded": False,
        "training_run": False,
        "inference_run": False,
        "source_data_modified": False,
        "prior_artifacts_modified": False,
        "runtime_seconds": round(time.time() - started, 2),
        "inputs": {
            "manifest_path": str(MANIFEST),
            "manifest_sha256": manifest_sha,
            "exp005_11_report_path": str(EXP11_REPORT),
            "exp005_11_report_sha256": exp11_sha,
            "exp005_11_report_available": bool(exp11),
        },
        "scene_counts": dict(counts),
        "parse_errors": parse_errors,
        "test_records_skipped_without_json_parse": skipped,
        "duplicate_scene_ids_within_split": duplicate_ids,
        "cross_split_scene_id_collisions": cross_ids,
        "date_counts": {s: dict(date_by_split[s]) for s in SPLITS},
        "dates_shared_between_splits": date_overlap,
        "spatial_grid_configuration_fingerprints": grid_values,
        "zoom_configuration_fingerprints": zoom_values,
        "metadata_candidate_keys": sorted(all_metadata_keys),
        "comparable_metadata_keys": comparable_keys,
        "shared_metadata_values_across_splits": shared_metadata_values,
        "filename_derived_source_candidates_shared_across_splits": shared_source_candidates,
        "filename_candidate_limit": (
            "Filename stems are weak provenance candidates only; they do not prove "
            "field, plot, flight, campaign, acquisition identity or spatial adjacency."
        ),
        "spatial_independence": {
            "status": "NOT_VERIFIED",
            "reason": (
                "The known manifest schema has no confirmed per-scene coordinates, "
                "field/plot IDs, acquisition footprints or spatial tile indices. "
                "A shared spatial_grid schema is a layout configuration, not a location."
            ),
        },
        "temporal_independence": {
            "status": "NOT_VERIFIED",
            "reason": (
                "Acquisition dates overlap across train and validation. Date overlap "
                "alone neither proves leakage nor independence; campaign/flight/session "
                "group identifiers are not established."
            ),
        },
        "decision": "NOT_READY_FOR_TRAINING",
        "gates": {
            "expected_train_val_counts": counts.get("train") == 104 and counts.get("val") == 26,
            "no_duplicate_scene_ids_within_split": not any(duplicate_ids.values()),
            "no_cross_split_scene_id_collision": not cross_ids,
            "no_filename_source_candidate_collision": not shared_source_candidates,
            "spatial_independence_proven": False,
            "temporal_independence_proven": False,
            "manifest_parse_clean": not parse_errors,
        },
        "required_evidence": [
            "Original dataset documentation defining scene IDs and acquisition naming.",
            "Per-scene field/plot/parcel identifiers or source acquisition/flight/campaign IDs.",
            "Geographic coordinates, footprints, or documented spatial tile indices in a common CRS.",
            "A source-level split policy showing grouping before tile/patch extraction.",
            "If geographic metadata is unavailable, an explicit limitation and a redesigned grouped validation protocol before claims of spatial generalization.",
        ],
    }

    with (reports / "scene_grouping_inventory.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["scene_id", "split", "date"])
        writer.writeheader()
        writer.writerows(rows)
    (reports / "EXP-005.12-REPORT.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    md = [
        "# EXP-005.12 — Metadata-only split-independence audit",
        f"- Run: {run_id}",
        f"- Manifest SHA-256: {manifest_sha}",
        "- TEST parsed: no",
        "- Raster/mask assets opened: no",
        "- Training/inference: not run",
        "",
        "## Decision",
        "- NOT_READY_FOR_TRAINING",
        "",
        "## Findings",
        f"- Train/validation scenes: {counts.get('train', 0)} / {counts.get('val', 0)}",
        f"- Dates shared across splits: {', '.join(date_overlap) if date_overlap else 'none'}",
        f"- Cross-split scene ID collisions: {len(cross_ids)}",
        f"- Filename-derived source candidates shared: {len(shared_source_candidates)}",
        f"- Candidate metadata keys: {', '.join(sorted(all_metadata_keys)) if all_metadata_keys else 'none'}",
        "- Spatial independence: NOT VERIFIED",
        "- Temporal independence: NOT VERIFIED",
        "",
        "## Interpretation guardrails",
        "- Shared dates do not prove leakage.",
        "- A shared spatial_grid configuration does not identify geographic location.",
        "- Filename-derived candidates are not verified acquisition identifiers.",
        "- No raster or mask bytes were opened by this experiment.",
        "",
        "## Gates",
    ] + [f"- {'PASS' if value else 'OPEN'} — {key}" for key, value in report["gates"].items()]
    (reports / "EXP-005.12-REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    sums = out / "SHA256SUMS.txt"
    files = sorted(p for p in out.rglob("*") if p.is_file() and p != sums)
    sums.write_text("".join(f"{sha256(p)}  {p.relative_to(out)}\n" for p in files), encoding="utf-8")

    print("EXP-005.12 — METADATA-ONLY AUDIT COMPLETE")
    print(f"Output: {out}")
    print(f"Scenes: train={counts.get('train', 0)} val={counts.get('val', 0)}")
    print(f"Shared dates: {len(date_overlap)}")
    print(f"Cross-split scene IDs: {len(cross_ids)}")
    print(f"Shared filename candidates: {len(shared_source_candidates)}")
    print("Spatial independence: NOT VERIFIED")
    print("Temporal independence: NOT VERIFIED")
    print("Decision: NOT_READY_FOR_TRAINING")
    print("No raster/mask opened; no TEST parsed; no training/inference.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"AUDIT STOPPED SAFELY: {type(exc).__name__}: {exc}", flush=True)
        raise
