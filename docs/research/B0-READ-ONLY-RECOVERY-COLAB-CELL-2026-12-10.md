# B0 read-only recovery — single Colab cell

**Purpose:** locate B0 notebook/evaluator/runtime evidence and hash the two validation inputs without modifying existing files or accessing the test split.

Run this as one cell in the Colab session with Google Drive access. It performs filesystem reads only. It does not execute notebooks, model inference, training, or evaluation; it does not write files.

```python
# VYRA / EXP-001A — B0 read-only evidence recovery
# READ ONLY: no file writes, no notebook execution, no model loading, no test split access.

from pathlib import Path
import os, json, hashlib, re, sys, platform, importlib.metadata as md

ROOT = Path("/content/drive/MyDrive/ArqTechLabs/Agri-Intelligence")
if not ROOT.exists():
    from google.colab import drive
    drive.mount("/content/drive")
assert ROOT.exists(), f"Drive project root not found: {ROOT}"

TOKENS = (
    "ap_per_class", "compute_ap", "DetMetrics", "ap_class_index", "results_dict",
    "mAP50", "mAP50-95", "map50", "map50-95", "ap_by_iou", "precision_recall_curve",
    "B0_NATIVE_INFERENCE", "B0_NATIVE_20261208T033259Z", "B0_FORENSIC",
    "max_det", "agnostic_nms", "rect", "augment", "half"
)
SKIP_DIRS = {".git", "__pycache__", ".ipynb_checkpoints", "node_modules"}
NOTEBOOK_LIMIT = 2500
TEXT_LIMIT = 1800

def sha256_file(p, chunk=1024*1024):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b: break
            h.update(b)
    return h.hexdigest()

def safe_walk_files(base, suffixes):
    found = []
    for current, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            p = Path(current) / name
            if p.suffix.lower() in suffixes:
                found.append(p)
    return found

print("=== 0. SCOPE ===")
print("ROOT:", ROOT)
print("READ_ONLY: True | NOTEBOOKS_EXECUTED: False | TEST_SPLIT_ACCESSED: False")
print("This cell's runtime versions are NOT assumed to be the historical B0 runtime.")

print("\n=== 1. CURRENT INSPECTION RUNTIME (not historical B0 proof) ===")
print("Python:", sys.version.replace("\n", " "))
print("Platform:", platform.platform())
for package in ("ultralytics", "torch", "numpy", "pycocotools", "Pillow", "rasterio"):
    try: print(package + ":", md.version(package))
    except Exception: print(package + ": NOT_INSTALLED")
try:
    import torch
    print("CUDA available now:", torch.cuda.is_available())
    if torch.cuda.is_available():
        print("CUDA runtime now:", torch.version.cuda)
        print("GPU now:", torch.cuda.get_device_name(0))
except Exception as e:
    print("Torch runtime inspection:", type(e).__name__, str(e)[:180])

print("\n=== 2. NOTEBOOKS WITH B0 / EVALUATOR EVIDENCE ===")
notebooks = safe_walk_files(ROOT, {".ipynb"})
print("Notebook files found:", len(notebooks))
matches = []
for p in notebooks[:NOTEBOOK_LIMIT]:
    try:
        nb = json.loads(p.read_text(encoding="utf-8"))
        cells = nb.get("cells", [])
        hit_cells = []
        executed = 0
        for i, cell in enumerate(cells):
            source = "".join(cell.get("source", []))
            outputs = cell.get("outputs", [])
            if cell.get("execution_count") is not None: executed += 1
            output_text = ""
            for out in outputs:
                output_text += "".join(out.get("text", []))
                data = out.get("data", {})
                output_text += str(data.get("text/plain", ""))
            hay = source + "\n" + output_text
            hits = [t for t in TOKENS if t.lower() in hay.lower()]
            if hits:
                hit_cells.append((i, hits, source[:TEXT_LIMIT], output_text[:700]))
        if hit_cells:
            matches.append((p, nb.get("metadata", {}), len(cells), executed, hit_cells))
    except Exception as e:
        continue

for p, meta, n_cells, executed, hit_cells in matches:
    print("\nNOTEBOOK:", p)
    print("SHA256:", sha256_file(p))
    print("CELLS:", n_cells, "| CELLS_WITH_EXECUTION_COUNT:", executed)
    print("KERNEL:", meta.get("kernelspec", {}))
    for i, hits, source, output in hit_cells[:12]:
        print(f"  CELL {i} | MATCHES: {', '.join(hits)}")
        print("  SOURCE:", re.sub(r"\s+", " ", source)[:900])
        if output.strip():
            print("  SAVED OUTPUT:", re.sub(r"\s+", " ", output)[:450])
if not matches:
    print("No matching notebook cells found in scanned notebooks.")
if len(notebooks) > NOTEBOOK_LIMIT:
    print("WARNING: notebook scan capped at", NOTEBOOK_LIMIT, "of", len(notebooks), "files.")

print("\n=== 3. B0-NAMED METRICS / CONFIG / REPORT FILES ===")
candidate_files = []
for suffixes in ({".json", ".yaml", ".yml", ".csv", ".log", ".txt"}):
    candidate_files.extend(safe_walk_files(ROOT / "artifacts", suffixes) if (ROOT / "artifacts").exists() else [])
seen = set()
for p in sorted(candidate_files):
    if str(p) in seen: continue
    seen.add(str(p))
    name = p.name.lower()
    if any(k in name for k in ("b0", "args.yaml", "results.csv", "metrics", "eval", "execution")):
        try:
            size = p.stat().st_size
            print(f"{p} | bytes={size} | sha256={sha256_file(p) if size <= 80*1024*1024 else 'SKIPPED_OVER_80MB'}")
            if p.suffix.lower() in {".yaml", ".yml"}:
                print("  YAML PREVIEW:", p.read_text(errors="replace")[:900].replace("\n", " | "))
            elif p.suffix.lower() == ".json" and size <= 2*1024*1024:
                obj = json.loads(p.read_text(errors="replace"))
                if isinstance(obj, dict):
                    print("  JSON KEYS:", list(obj.keys())[:70])
                    for k in ("run_id", "model_name", "imgsz", "conf", "iou", "max_det",
                              "half", "batch", "rect", "augment", "agnostic_nms",
                              "metrics", "ap_by_iou", "predictions_count",
                              "predictions_at_operating_confidence", "test_split_accessed"):
                        if k in obj: print(f"  {k}:", str(obj[k])[:500])
        except Exception as e:
            print("  READ_ERROR:", type(e).__name__, str(e)[:150])

print("\n=== 4. EXACT B0 PAYLOAD / REPORT LOCATORS ===")
for p in ROOT.rglob("B0_NATIVE_ARTIFACT_PAYLOAD.json"):
    print("PAYLOAD:", p, "| bytes:", p.stat().st_size, "| sha256:", sha256_file(p))
for p in ROOT.rglob("B0_NATIVE_INTEGRATION_REPORT.json"):
    print("INTEGRATION_REPORT:", p, "| bytes:", p.stat().st_size, "| sha256:", sha256_file(p))
for p in ROOT.rglob("B0_EXECUTION_REPORT.json"):
    print("EXECUTION_REPORT:", p, "| bytes:", p.stat().st_size, "| sha256:", sha256_file(p))
for p in ROOT.rglob("B0_DIRECT_CHECKPOINT_COMPARISON.json"):
    print("CHECKPOINT_COMPARISON:", p, "| bytes:", p.stat().st_size, "| sha256:", sha256_file(p))

print("\n=== 5. HASHES OF THE TWO VALIDATION IMAGES AND LABELS ONLY ===")
# Restrict search to the frozen EXP-001A materialization and the two named validation stems.
MAT = ROOT / "artifacts" / "exp001a" / "materialized_8_tiles_v2"
TARGET_STEMS = {"18595_247720", "24374_250058"}
for subdir in ("images/val", "labels/val"):
    base = MAT / subdir
    print("\n", subdir, "| exists:", base.exists())
    if not base.exists(): continue
    for p in sorted(base.iterdir()):
        if p.is_file() and p.stem in TARGET_STEMS:
            print(p.name, "| bytes:", p.stat().st_size, "| sha256:", sha256_file(p))
    present = {p.stem for p in base.iterdir() if p.is_file() and p.stem in TARGET_STEMS}
    print("TARGETS_FOUND:", sorted(present), "| MISSING:", sorted(TARGET_STEMS - present))

print("\n=== 6. IMPORTANT INTERPRETATION ===")
print("- Notebook source and saved outputs are evidence candidates, not proof of execution in the B0 run.")
print("- Current package versions above are not historical B0 versions.")
print("- A missing args.yaml or notebook match is not proof that none existed.")
print("- This cell intentionally does not inspect test images or test labels.")
print("- Copy the complete output back for the next focused reproduction step.")
```

## Expected handoff

Return the complete cell output. The next step is to select the strongest B0 notebook/config evidence and inspect the exact payload/GT schemas, then reproduce candidate AP implementations in a separate output directory. Do not run `model.val()` as a substitute before proving protocol equivalence.
