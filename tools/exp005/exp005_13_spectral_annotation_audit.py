#!/usr/bin/env python3
"""EXP-005.13 read-only spectral and annotation audit.

Reads only train/validation assets referenced by the frozen EXP-004.5 manifest.
TEST records are skipped before JSON parsing and TEST paths are never resolved.
No training, inference, model loading, optimizer steps, or source-data mutation.
"""
import csv, hashlib, json, re, time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/content/drive/MyDrive/ArqTechLabs/Agri-Intelligence")
MANIFEST = ROOT / "EXP-004/WEEDSGALORE_20261217T161451Z/adapter/EXP-004.5/scenes.jsonl"
DATASET_ROOT = ROOT / "EXP-004/WEEDSGALORE_20261217T161451Z/dataset/weedsgalore-dataset"
OUT_BASE = ROOT / "EXP-005/EXP-005.13"
EXPECTED_SCENES = {"train": 104, "val": 26}
EXPECTED_BANDS = {"B", "G", "R", "NIR", "RE"}
EXPECTED_CLASSES = ["background", "maize", "amaranth", "barnyard_grass", "quickweed", "weed_other"]

def sha256(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(4*1024*1024),b""): h.update(b)
    return h.hexdigest()

def walk_assets(value, prefix=""):
    out=[]
    if isinstance(value,dict):
        for k,v in value.items():
            out.extend(walk_assets(v,f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(value,list):
        for i,v in enumerate(value): out.extend(walk_assets(v,f"{prefix}[{i}]"))
    elif isinstance(value,str) and ("/" in value or "\\" in value):
        out.append((prefix,value))
    return out

def resolve(raw):
    p=Path(raw)
    candidates=[p] if p.is_absolute() else [DATASET_ROOT/p, MANIFEST.parent/p, MANIFEST.parent.parent/p, ROOT/p]
    for q in candidates:
        try:
            if q.is_file(): return q.resolve()
        except OSError: pass
    return None

def read_array(path):
    import numpy as np
    info={"path":str(path),"bytes":path.stat().st_size,"sha256":sha256(path)}
    arr=None
    # PNGs in this dataset are single-band 16-bit images/masks; use PIL as fallback.
    try:
        import rasterio
        with rasterio.open(path) as ds:
            info.update(width=ds.width,height=ds.height,count=ds.count,dtypes=list(ds.dtypes),
                        crs=str(ds.crs) if ds.crs else None,nodata=ds.nodata,driver=ds.driver)
            if ds.count==1: arr=ds.read(1)
            elif ds.count>1: arr=ds.read()
    except Exception as raster_error:
        info["rasterio_note"]=type(raster_error).__name__
        try:
            from PIL import Image
            with Image.open(path) as im:
                info.update(width=im.width,height=im.height,mode=im.mode)
                arr=np.asarray(im).copy()
        except Exception as image_error:
            info["read_error"]=f"{type(image_error).__name__}: {image_error}"
    if arr is not None:
        a=np.asarray(arr)
        info["shape"]=list(a.shape); info["dtype"]=str(a.dtype)
        if a.size:
            finite=np.isfinite(a)
            info["nonfinite_count"]=int(a.size-finite.sum())
            if finite.any():
                vals=a[finite]
                info["min"]=float(vals.min()); info["max"]=float(vals.max())
                info["mean"]=float(vals.mean())
                info["p01"]=float(np.percentile(vals,1))
                info["p50"]=float(np.percentile(vals,50))
                info["p99"]=float(np.percentile(vals,99))
                info["zero_count"]=int(np.count_nonzero(vals==0))
                info["max_value_count"]=int(np.count_nonzero(vals==vals.max()))
                if a.ndim==2 and a.dtype==np.uint8:
                    u,c=np.unique(a,return_counts=True)
                    info["value_counts"]={str(x.item()):int(y) for x,y in zip(u,c)}
                    info["unique_values"]=[int(x) for x in u.tolist()]
        return info,a
    return info,None

def main():
    start=time.time()
    run_id=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out=OUT_BASE/run_id
    reports=out/"reports"
    reports.mkdir(parents=True,exist_ok=False)
    print("EXP-005.13 — READ-ONLY SPECTRAL + ANNOTATION AUDIT",flush=True)
    if not MANIFEST.is_file(): raise FileNotFoundError(MANIFEST)
    manifest_hash=sha256(MANIFEST)

    scenes=[]; parse_errors=[]; test_skipped=0
    with MANIFEST.open(encoding="utf-8") as f:
        for line_no,line in enumerate(f,1):
            m=re.search(r'"split"\s*:\s*"(train|val|test)"',line)
            if not m:
                parse_errors.append({"line":line_no,"error":"split token missing"})
                continue
            split=m.group(1)
            if split=="test":
                test_skipped+=1
                continue
            if split not in ("train","val"): continue
            try:
                obj=json.loads(line)
                if obj.get("split")!=split: raise ValueError("split token mismatch")
                scenes.append(obj)
            except Exception as e: parse_errors.append({"line":line_no,"error":str(e)})

    counts=Counter(s.get("split") for s in scenes)
    band_labels=Counter()
    semantic_global=defaultdict(Counter)
    instance_global=defaultdict(Counter)
    dtype_global=defaultdict(Counter)
    range_global=defaultdict(list)
    scene_rows=[]; asset_rows=[]; errors=[]
    dims_by_scene=defaultdict(dict)
    semantic_value_examples=defaultdict(list)
    class_map_candidates=set()

    for si,scene in enumerate(scenes,1):
        sid=str(scene.get("scene_id","")); split=scene.get("split")
        bands=scene.get("bands") if isinstance(scene.get("bands"),dict) else {}
        masks=scene.get("masks") if isinstance(scene.get("masks"),dict) else {}
        labels=set(bands.keys())
        band_labels.update(labels)
        expected_present=labels==EXPECTED_BANDS
        per_scene={}
        for label,raw in bands.items():
            path=resolve(raw.get("path") if isinstance(raw,dict) else raw)
            if not path:
                errors.append({"scene_id":sid,"kind":"unresolved_band","label":label,"reference":raw})
                continue
            info,arr=read_array(path)
            if info.get("read_error"):
                errors.append({"scene_id":sid,"kind":"band_read_error","label":label,"path":str(path),"error":info["read_error"]})
            dtype_global[label][info.get("dtype","unknown")]+=1
            if "min" in info: range_global[label].append([info["min"],info["max"]])
            dims_by_scene[sid][f"band:{label}"]=info.get("shape") or [info.get("height"),info.get("width")]
            per_scene[label]=info
            asset_rows.append({"scene_id":sid,"split":split,"kind":"band","label":label,
                               "path":str(path),"sha256":info["sha256"],"dtype":info.get("dtype"),
                               "shape":json.dumps(info.get("shape")),"min":info.get("min"),
                               "max":info.get("max"),"nonfinite":info.get("nonfinite_count")})
        mask_infos={}
        for label,raw in masks.items():
            path=resolve(raw.get("path") if isinstance(raw,dict) else raw)
            if not path:
                errors.append({"scene_id":sid,"kind":"unresolved_mask","label":label,"reference":raw})
                continue
            info,arr=read_array(path)
            if info.get("read_error"):
                errors.append({"scene_id":sid,"kind":"mask_read_error","label":label,"path":str(path),"error":info["read_error"]})
            mask_infos[label]=info
            dims_by_scene[sid][f"mask:{label}"]=info.get("shape") or [info.get("height"),info.get("width")]
            if "value_counts" in info:
                target=semantic_global if "semantic" in label.lower() else instance_global
                for val,n in info["value_counts"].items(): target[(split,label)][int(val)]+=int(n)
                if "semantic" in label.lower():
                    semantic_value_examples[(split,label)].append(info["unique_values"])
            asset_rows.append({"scene_id":sid,"split":split,"kind":"mask","label":label,
                               "path":str(path),"sha256":info["sha256"],"dtype":info.get("dtype"),
                               "shape":json.dumps(info.get("shape")),"min":info.get("min"),
                               "max":info.get("max"),"nonfinite":info.get("nonfinite_count"),
                               "unique_values":json.dumps(info.get("unique_values"))})
        scene_rows.append({
            "scene_id":sid,"split":split,"date":scene.get("date"),
            "band_labels":"|".join(sorted(labels)),"expected_five_band_set":expected_present,
            "band_asset_count":len(per_scene),"mask_labels":"|".join(sorted(masks)),
            "semantic_values_observed":"|".join(str(x) for x in sorted(set(
                int(v) for k,info in mask_infos.items() if "semantic" in k.lower()
                for v in info.get("unique_values",[])))),
            "instance_unique_value_count":sum(len(v) for k,v in mask_infos.items() if "instance" in k.lower()),
        })
        if si%10==0: print(f"  Inspected {si}/{len(scenes)} train/val scenes",flush=True)

    dimension_mismatches=[]
    for sid,assets in dims_by_scene.items():
        normalized={}
        for key,shape in assets.items():
            if shape and len(shape)>=2 and shape[-2] is not None and shape[-1] is not None:
                normalized[key]=(int(shape[-2]),int(shape[-1]))
        if len(set(normalized.values()))>1:
            dimension_mismatches.append({"scene_id":sid,"dimensions":normalized})

    semantic_summary={}
    for (split,label),counts_map in semantic_global.items():
        semantic_summary[f"{split}:{label}"]={
            "pixel_counts":dict(sorted(counts_map.items())),
            "unique_values":sorted(counts_map.keys()),
            "pixels":sum(counts_map.values())
        }
    instance_summary={}
    for (split,label),counts_map in instance_global.items():
        instance_summary[f"{split}:{label}"]={
            "background_pixels":counts_map.get(0,0),
            "nonzero_instance_id_count":len([x for x in counts_map if x!=0]),
            "nonzero_pixel_count":sum(n for x,n in counts_map.items() if x!=0),
            "max_id":max(counts_map) if counts_map else None
        }

    gates={
        "expected_train_val_scene_counts":counts.get("train")==104 and counts.get("val")==26,
        "no_manifest_parse_errors":not parse_errors,
        "all_scenes_have_exact_five_band_label_set":all(x["expected_five_band_set"] for x in scene_rows),
        "all_referenced_assets_resolved":not errors,
        "no_detected_band_mask_dimension_mismatch":not dimension_mismatches,
        "all_band_arrays_finite":all((r.get("nonfinite") or 0)==0 for r in asset_rows if r["kind"]=="band"),
        "semantic_label_mapping_verified":False,
        "instance_mask_semantics_verified":False,
        "radiometric_calibration_verified":False,
        "five_band_spatial_coregistration_verified":False,
        "human_visual_review_completed":False
    }
    report={
        "experiment":"EXP-005.13","run_id":run_id,"status":"READ_ONLY_ASSET_AUDIT",
        "test_records_parsed":False,"test_assets_resolved_or_opened":False,
        "training_run":False,"inference_run":False,"model_weights_loaded":False,
        "source_data_modified":False,"prior_artifacts_modified":False,
        "manifest":{"path":str(MANIFEST),"sha256":manifest_hash,"scene_counts":dict(counts),
                    "parse_errors":parse_errors,"test_records_skipped":test_skipped},
        "band_audit":{"expected_labels":sorted(EXPECTED_BANDS),"observed_label_counts":dict(band_labels),
                      "dtype_counts":{k:dict(v) for k,v in dtype_global.items()},
                      "observed_ranges":{k:{"min":min(x[0] for x in v),"max":max(x[1] for x in v)}
                                         for k,v in range_global.items()}},
        "annotation_audit":{"semantic_masks":semantic_summary,"instance_masks":instance_summary,
                            "class_names_expected_from_training_record":EXPECTED_CLASSES,
                            "semantic_value_to_class_mapping":"NOT PROVIDED / NOT VERIFIED"},
        "dimension_mismatches":dimension_mismatches,
        "errors":errors[:200],
        "gates":gates,
        "decision":"NOT_READY_FOR_TRAINING",
        "limitations":[
            "Matching array dimensions do not prove sub-pixel co-registration.",
            "Observed digital-number ranges do not prove radiometric calibration or sensor comparability.",
            "Semantic mask values must be mapped using authoritative dataset documentation, not guessed.",
            "Instance IDs are object identifiers, not semantic class IDs unless documentation proves otherwise.",
            "No visual overlays were generated in this audit."
        ],
        "runtime_seconds":round(time.time()-start,2)
    }
    with (reports/"scene_annotation_inventory.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(scene_rows[0]) if scene_rows else ["scene_id","split"])
        w.writeheader(); w.writerows(scene_rows)
    with (reports/"asset_spectral_inventory.csv").open("w",newline="",encoding="utf-8") as f:
        fields=["scene_id","split","kind","label","path","sha256","dtype","shape","min","max","nonfinite","unique_values"]
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(asset_rows)
    (reports/"EXP-005.13-REPORT.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    lines=[
        "# EXP-005.13 — Read-only spectral and annotation audit",
        f"- Run: {run_id}",f"- Manifest SHA-256: {manifest_hash}",
        f"- Scenes: train={counts.get('train',0)} val={counts.get('val',0)}",
        "- TEST parsed/assets opened: no","- Training/inference/model loading: no",
        f"- Band labels observed: {dict(band_labels)}",
        f"- Dimension mismatches: {len(dimension_mismatches)}",
        f"- Asset errors: {len(errors)}",
        "- Semantic mapping: NOT VERIFIED","- Five-band co-registration: NOT VERIFIED",
        "- Decision: NOT_READY_FOR_TRAINING","","## Gates"
    ]+[f"- {'PASS' if v else 'OPEN'} — {k}" for k,v in gates.items()]
    (reports/"EXP-005.13-REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    sums=out/"SHA256SUMS.txt"
    files=sorted(p for p in out.rglob("*") if p.is_file() and p!=sums)
    sums.write_text("".join(f"{sha256(p)}  {p.relative_to(out)}\n" for p in files),encoding="utf-8")
    print("AUDIT COMPLETE — NO TRAINING OR INFERENCE")
    print(f"Output: {out}")
    print(f"Scenes: train={counts.get('train',0)} val={counts.get('val',0)}")
    print(f"Band labels: {dict(band_labels)}")
    print(f"Dimension mismatches: {len(dimension_mismatches)}")
    print(f"Asset errors: {len(errors)}")
    print("Semantic mapping: NOT VERIFIED")
    print("Five-band co-registration: NOT VERIFIED")
    print("Decision: NOT_READY_FOR_TRAINING")
    print("Share only this compact summary plus report JSON if needed.")

if __name__=="__main__":
    try: main()
    except Exception as e:
        print(f"AUDIT STOPPED SAFELY: {type(e).__name__}: {e}",flush=True)
        raise
