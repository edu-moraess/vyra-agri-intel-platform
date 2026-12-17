#!/usr/bin/env python3
"""EXP-005.11 consolidated read-only audit. Stops before training.

Only train/validation manifest records and their referenced assets are inspected.
TEST assets are never resolved/opened. No weights, training or inference.
Only new reports are written under EXP-005/EXP-005.11/<run_id>/.
"""
import csv, hashlib, json, re, time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/content/drive/MyDrive/ArqTechLabs/Agri-Intelligence")
EXP9 = ROOT / "EXP-005/EXP-005.9/20261217T184520Z"
EXP10 = ROOT / "EXP-005/EXP-005.10A/20261217T190234Z"
REPORT9 = EXP9 / "reports/EXP-005.9-REPORT.json"
REPORT10 = EXP10 / "reports/EXP-005.10A-REPORT.json"
CSV10 = EXP10 / "reports/per_class_metrics.csv"
CHECKPOINT = EXP9 / "checkpoints/best_model.pt"
MANIFEST = ROOT / "EXP-004/WEEDSGALORE_20261217T161451Z/adapter/EXP-004.5/scenes.jsonl"
EXPECTED = {
    "checkpoint": "642a4cd8ce775112cc237901a533c087c782280e2bafa4dd8c85c63bf8107352",
    "report9": "3e73e5f1f9bbc0ca5efeca93fb2f0c3c9261162ae3ac29b72c58ccfa837a1559",
    "report10": "388b68b6516c3329f2ba9ad9f3479bb640f13781e6fd5d15703587bbeb320fa3",
    "csv10": "834750a0d5cf09bd14cae5798a5aec5b47c241b449b1975de181e532a424c030",
}
CLASSES = ["background", "maize", "amaranth", "barnyard_grass", "quickweed", "weed_other"]
EXTS = {".tif", ".tiff", ".png", ".jpg", ".jpeg", ".bmp", ".npy", ".npz", ".jp2", ".img"}
VAL_CM = [
    [8538751,38149,42956,14124,3996,14632],
    [18204,229959,16139,1822,268,405],
    [15636,8029,287690,1257,4064,10057],
    [9162,997,1256,22487,444,5107],
    [1433,238,10771,336,17948,4678],
    [10013,1429,9692,4827,1869,11175],
]

def log(s): print(s, flush=True)
def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(4 * 1024 * 1024), b""): h.update(b)
    return h.hexdigest()
def verify(name, p, expected):
    r = {"name": name, "path": str(p), "exists": p.is_file(), "expected_sha256": expected}
    if p.is_file():
        r["sha256"] = digest(p)
        r["sha256_match"] = r["sha256"] == expected
        r["bytes"] = p.stat().st_size
    else:
        r.update(sha256=None, sha256_match=False)
    return r
def walk_refs(v, prefix=""):
    out = []
    if isinstance(v, dict):
        for k, x in v.items():
            out.extend(walk_refs(x, f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(v, list):
        for i, x in enumerate(v): out.extend(walk_refs(x, f"{prefix}[{i}]"))
    elif isinstance(v, str):
        p = Path(v)
        if p.suffix.lower() in EXTS or "/" in v or "\\" in v: out.append((prefix or "asset", v))
    return out
def resolve(raw, dataset_root):
    p = Path(raw)
    candidates = [p] if p.is_absolute() else [dataset_root/p, MANIFEST.parent/p, MANIFEST.parent.parent/p, ROOT/p]
    for q in candidates:
        try:
            if q.is_file(): return q.resolve()
        except OSError: pass
    return None
def matrix_metrics(cm):
    n = len(cm)
    if not n or any(len(r) != n for r in cm): raise ValueError("Invalid confusion matrix shape")
    rows = [sum(r) for r in cm]
    cols = [sum(cm[i][j] for i in range(n)) for j in range(n)]
    total = sum(rows); pc = {}
    for i, name in enumerate(CLASSES):
        tp = cm[i][i]; union = rows[i] + cols[i] - tp
        pc[name] = {"gt_pixels": rows[i], "predicted_pixels": cols[i], "tp": tp,
                    "iou": tp/union if union else None,
                    "precision": tp/cols[i] if cols[i] else None,
                    "recall": tp/rows[i] if rows[i] else None}
    return {"class_order": CLASSES, "row_totals": rows, "column_totals": cols,
            "total_pixels": total, "foreground_miou": sum(pc[x]["iou"] for x in CLASSES[1:])/5,
            "per_class": pc}
def inspect_asset(p):
    info = {"path": str(p), "bytes": p.stat().st_size, "sha256": digest(p)}
    arr = None
    try:
        import rasterio
        with rasterio.open(p) as ds:
            info.update(width=ds.width, height=ds.height, count=ds.count,
                        dtypes=list(ds.dtypes), crs=str(ds.crs) if ds.crs else None,
                        transform=list(ds.transform)[:6], nodata=ds.nodata, driver=ds.driver)
            if ds.count == 1: arr = ds.read(1)
    except Exception as e:
        info["rasterio_note"] = type(e).__name__
        try:
            import numpy as np
            if p.suffix.lower() == ".npy":
                arr = np.load(p, allow_pickle=False)
            elif p.suffix.lower() == ".npz":
                with np.load(p, allow_pickle=False) as z:
                    info["npz_keys"] = list(z.files)
                    if len(z.files) == 1: arr = z[z.files[0]]
            else:
                from PIL import Image
                with Image.open(p) as im:
                    info.update(width=im.width, height=im.height, mode=im.mode)
                    if im.mode in ("1","L","I","I;16","P"): arr = np.asarray(im)
        except Exception as e2:
            info["read_note"] = f"{type(e2).__name__}: {e2}"
    if arr is not None:
        import numpy as np
        a = np.asarray(arr)
        info["array_shape"] = list(a.shape); info["array_dtype"] = str(a.dtype)
        if a.size:
            info["min"] = float(np.nanmin(a)); info["max"] = float(np.nanmax(a))
            if a.ndim == 2:
                vals, cnt = np.unique(a, return_counts=True)
                if len(vals) <= 256:
                    info["value_counts"] = {str(v.item()): int(c) for v,c in zip(vals,cnt)}
                else:
                    info["unique_value_count"] = int(len(vals))
    return info

def main():
    started = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / "EXP-005/EXP-005.11" / run_id
    reports = out / "reports"
    reports.mkdir(parents=True, exist_ok=False)
    log("EXP-005.11 — READ-ONLY AUDIT; training/inference disabled")

    log("Gate 0: frozen artifact hashes")
    artifacts = [
        verify("checkpoint", CHECKPOINT, EXPECTED["checkpoint"]),
        verify("EXP-005.9 report", REPORT9, EXPECTED["report9"]),
        verify("EXP-005.10A report", REPORT10, EXPECTED["report10"]),
        verify("per_class_metrics.csv", CSV10, EXPECTED["csv10"]),
    ]
    r9 = json.loads(REPORT9.read_text()) if REPORT9.is_file() else {}
    r10 = json.loads(REPORT10.read_text()) if REPORT10.is_file() else {}
    dataset_meta = r10.get("dataset", {})
    dataset_root = Path(dataset_meta.get("root", str(ROOT)))
    if not dataset_root.is_absolute(): dataset_root = ROOT / dataset_root

    log("Gate 1: train/validation manifest only")
    scenes, parse_errors = [], []
    with MANIFEST.open(encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            # Read only the top-level split token first. For TEST/other records,
            # skip the line without parsing or inspecting the rest of its JSON.
            match = re.search(r'"split"\\s*:\\s*"(train|val|test)"', line)
            if not match:
                parse_errors.append({"line": line_no, "error": "top-level split token not found"})
                continue
            split = match.group(1)
            if split not in ("train", "val"):
                continue
            try:
                obj = json.loads(line)
                scenes.append(obj)
            except Exception as e:
                parse_errors.append({"line": line_no, "error": str(e)})

    counts = Counter(x.get("split") for x in scenes)
    ids = {sp: [str(x.get("scene_id")) for x in scenes if x.get("split")==sp] for sp in ("train","val")}
    duplicate_ids = {sp: sorted(k for k,v in Counter(ids[sp]).items() if v>1) for sp in ids}
    cross_ids = sorted(set(ids["train"]) & set(ids["val"]))
    dates = {sp: dict(Counter(str(x.get("date")) for x in scenes if x.get("split")==sp)) for sp in ids}
    grids = {sp: sorted({json.dumps(x.get("spatial_grid"),sort_keys=True) for x in scenes if x.get("split")==sp}) for sp in ids}
    zooms = {sp: sorted({json.dumps(x.get("zoom"),sort_keys=True) for x in scenes if x.get("split")==sp}) for sp in ids}

    refs, unresolved, scene_refs = [], [], defaultdict(list)
    for scene in scenes:
        sid, split = str(scene.get("scene_id")), scene.get("split")
        for section in ("bands","masks"):
            for label, raw in walk_refs(scene.get(section)):
                p = resolve(raw, dataset_root)
                rec = {"scene_id":sid,"split":split,"section":section,"label":label,
                       "raw":raw,"path":str(p) if p else None,"exists":bool(p)}
                refs.append(rec); scene_refs[sid].append(rec)
                if not p: unresolved.append(rec)

    log(f"  Scenes: train={counts.get('train',0)} val={counts.get('val',0)}")
    log(f"  Asset references: {len(refs)}; unresolved: {len(unresolved)}")
    log("Gate 2: hash and inspect resolved train/validation assets")
    inspected, path_splits, hash_splits, errors = {}, defaultdict(set), defaultdict(set), []
    for i, rec in enumerate(refs,1):
        if not rec["exists"]: continue
        p = Path(rec["path"]); path_splits[str(p)].add(rec["split"])
        if str(p) not in inspected:
            try: inspected[str(p)] = inspect_asset(p)
            except Exception as e: errors.append({"path":str(p),"error":f"{type(e).__name__}: {e}"})
        h = inspected.get(str(p),{}).get("sha256")
        if h: hash_splits[h].add(rec["split"])
        if i % 100 == 0: log(f"  Processed {i}/{len(refs)} asset references")
    shared_paths = sorted(p for p,s in path_splits.items() if len(s)>1)
    shared_hashes = sorted(h for h,s in hash_splits.items() if len(s)>1)

    scene_rows = []
    for x in scenes:
        sid = str(x.get("scene_id")); rr = scene_refs[sid]
        dims = []
        for rec in rr:
            inf = inspected.get(rec.get("path") or "",{})
            if inf.get("width") and inf.get("height"):
                dims.append(f"{Path(rec['path']).name}:{inf['width']}x{inf['height']}")
            elif inf.get("array_shape"): dims.append(f"{Path(rec['path']).name}:{inf['array_shape']}")
        scene_rows.append({
            "scene_id":sid,"split":x.get("split"),"date":x.get("date"),
            "manifest_width":x.get("width"),"manifest_height":x.get("height"),
            "band_refs":sum(r["section"]=="bands" for r in rr),
            "mask_refs":sum(r["section"]=="masks" for r in rr),
            "resolved_refs":sum(r["exists"] for r in rr),
            "unresolved_refs":sum(not r["exists"] for r in rr),
            "asset_dimensions":" | ".join(dims),
        })

    mask_samples = []
    for rec in refs:
        if rec["section"]=="masks" and rec["exists"]:
            inf = inspected.get(rec["path"],{})
            if "value_counts" in inf:
                mask_samples.append({"scene_id":rec["scene_id"],"split":rec["split"],
                                     "label":rec["label"],"shape":inf.get("array_shape"),
                                     "dtype":inf.get("array_dtype"),"value_counts":inf["value_counts"]})

    # Compare raster dimensions within each scene where metadata is available.
    dimension_mismatches = []
    dimension_unknown_assets = []
    for scene in scenes:
        sid = str(scene.get("scene_id"))
        known_dims = {}
        for rec in scene_refs[sid]:
            if not rec["exists"]:
                continue
            inf = inspected.get(rec["path"], {})
            if inf.get("width") and inf.get("height"):
                known_dims[rec["path"]] = [inf["width"], inf["height"]]
            else:
                dimension_unknown_assets.append(rec["path"])
        distinct = {tuple(v) for v in known_dims.values()}
        if len(distinct) > 1:
            dimension_mismatches.append({
                "scene_id": sid,
                "split": scene.get("split"),
                "dimensions": known_dims,
            })

    csv_summary = {"path":str(CSV10),"exists":CSV10.is_file(),"sha256_match":False}
    if CSV10.is_file():
        csv_summary["sha256"] = digest(CSV10)
        csv_summary["sha256_match"] = csv_summary["sha256"]==EXPECTED["csv10"]
        with CSV10.open(encoding="utf-8",newline="") as f: csv_rows=list(csv.DictReader(f))
        csv_summary["row_count"] = len(csv_rows)
        csv_summary["gt_pixels_sum"] = sum(int(float(x["gt_pixels"])) for x in csv_rows)
        csv_summary["classes"] = [x.get("class") for x in csv_rows]

    cm = matrix_metrics(VAL_CM)
    train_pixel_count = r9.get("normalization",{}).get("train_pixel_count")
    gates = {
        "artifact_hashes": all(x["sha256_match"] for x in artifacts),
        "manifest_104_train_26_val": counts.get("train")==104 and counts.get("val")==26,
        "no_duplicate_scene_ids": not any(duplicate_ids.values()),
        "no_cross_split_scene_id_collision": not cross_ids,
        "no_cross_split_shared_asset_paths": not shared_paths,
        "no_cross_split_identical_asset_hashes": not shared_hashes,
        "all_asset_references_resolved": not unresolved,
        "no_detected_intra_scene_dimension_mismatch": not dimension_mismatches,
        "combined_csv_scope_46_8m": csv_summary.get("gt_pixels_sum")==46800000,
        "validation_matrix_scope_9_36m": cm["total_pixels"]==9360000,
        "training_normalization_scope_37_44m": train_pixel_count==37440000,
        "evaluation_code_metric_reproduction": False,
        "spatial_temporal_independence_proven": False,
        "annotation_semantics_reviewed": False,
        "five_band_order_and_coregistration_proven": False,
        "human_visual_review_completed": False,
    }

    log("Writing only new EXP-005.11 reports")
    with (reports/"scene_inventory.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(scene_rows[0]) if scene_rows else ["scene_id","split"])
        w.writeheader(); w.writerows(scene_rows)
    with (reports/"asset_inventory.csv").open("w",newline="",encoding="utf-8") as f:
        fields=["scene_id","split","section","label","raw","path","exists"]
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(refs)

    report = {
        "experiment":"EXP-005.11","run_id":run_id,"status":"READ_ONLY_AUDIT_STOP_BEFORE_TRAINING",
        "test_split_accessed":False,"test_assets_resolved_or_opened":False,
        "model_weights_loaded":False,"training_run":False,"inference_run":False,
        "source_data_modified":False,"prior_artifacts_modified":False,
        "runtime_seconds":round(time.time()-started,2),
        "output_root":str(out),"artifact_checks":artifacts,
        "manifest":{"scene_counts":dict(counts),"parse_errors":parse_errors,
                    "duplicate_ids_within_split":duplicate_ids,"cross_split_ids":cross_ids,
                    "date_counts":dates,"spatial_grid_configs":grids,"zoom_configs":zooms,
                    "fields":sorted({k for x in scenes for k in x})},
        "assets":{"references":len(refs),"resolved":sum(x["exists"] for x in refs),
                  "unresolved":len(unresolved),"unresolved_samples":unresolved[:40],
                  "cross_split_shared_paths":shared_paths[:100],
                  "cross_split_identical_sha256":shared_hashes[:100],
                  "inspection_errors":errors[:40],"inspected_asset_metadata":inspected,
                  "dimension_mismatches":dimension_mismatches,
                  "dimension_unknown_asset_count":len(set(dimension_unknown_assets)),
                  "mask_value_samples":mask_samples[:100]},
        "csv":csv_summary,"validation_confusion_matrix":cm,
        "scope":{"train_pixel_count":train_pixel_count,
                 "exp10_total_pixels":dataset_meta.get("total_pixels"),
                 "csv_gt_pixels_sum":csv_summary.get("gt_pixels_sum"),
                 "validation_matrix_pixels":cm["total_pixels"]},
        "gate_status":gates,
        "training_entry_decision":"NOT_READY_FOR_TRAINING",
        "required_before_training":[
            "Resolve or explain every missing asset reference.",
            "Confirm band names/order, raster dimensions, dtype, valid ranges and no-data.",
            "Verify semantic/instance mask conventions, class IDs, ignore pixels and annotation consistency.",
            "Establish spatial/temporal independence using source identifiers and geographic metadata.",
            "Inspect evaluation code and reproduce validation metrics from raw predictions/targets without TEST.",
            "Complete stratified human review of train/validation image-mask overlays and dominant errors.",
            "Review this dossier and authorize a separate controlled-training proposal."
        ]
    }
    (reports/"EXP-005.11-REPORT.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    md = [
        "# EXP-005.11 — Read-only audit",
        f"- Run: {run_id}",
        "- TEST accessed: no",
        "- Training/inference: not run",
        "- Source data modified: no",
        "",
        "## Gate summary",
    ] + [f"- {'PASS' if v else 'OPEN'} — {k}" for k,v in gates.items()] + [
        "", "## Main counts",
        f"- Train/validation scenes: {counts.get('train',0)} / {counts.get('val',0)}",
        f"- Asset refs resolved/unresolved: {sum(x['exists'] for x in refs)} / {len(unresolved)}",
        f"- Cross-split identical hashes: {len(shared_hashes)}",
        f"- Validation pixels: {cm['total_pixels']}",
        f"- Validation foreground mIoU (recomputed matrix): {cm['foreground_miou']:.8f}",
        "", "## Decision",
        "- NOT_READY_FOR_TRAINING",
        "", "## Required before training",
    ] + [f"- {x}" for x in report["required_before_training"]]
    (reports/"EXP-005.11-REPORT.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    sums = out/"SHA256SUMS.txt"
    files = sorted(p for p in out.rglob("*") if p.is_file() and p!=sums)
    sums.write_text("".join(f"{digest(p)}  {p.relative_to(out)}\n" for p in files),encoding="utf-8")

    log("")
    log("AUDIT COMPLETE — NO TRAINING OR INFERENCE")
    log(f"Output: {out}")
    log(f"Unresolved asset references: {len(unresolved)}")
    log(f"Cross-split identical asset hashes: {len(shared_hashes)}")
    log("Decision: NOT_READY_FOR_TRAINING")
    log("Final gate summary:")
    for k,v in gates.items(): log(f"  {'PASS' if v else 'OPEN'} {k}")
    log("Share only this compact summary plus the report JSON if needed.")

if __name__ == "__main__":
    try: main()
    except Exception as e:
        log(f"AUDIT STOPPED SAFELY: {type(e).__name__}: {e}")
        log("No training or inference was started.")
        raise
