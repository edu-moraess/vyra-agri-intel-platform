# B0 evaluator reproduction and evidence reconciliation

**Date:** 2026-12-10  
**Status:** payload/matching geometric reconciliation PASS; evaluator/AP reproduction pending  
**Branch:** `research/b1-resolution-ablation-20261210`  
**Related experiment:** EXP-001A / B0 native inference  
**Decision:** B1-R1280 remains blocked until the evaluator and R1024 control pass the gates below.

## 1. Purpose

Establish functional equivalence between a reproducible evaluator and the metric protocol that produced the published B0 native inference report. Reconcile known count and checkpoint-provenance discrepancies without modifying original artifacts. This document authorizes read-only evidence recovery and new, isolated reproduction artifacts only.

It does **not** authorize training, dataset modification, test-split access, production deployment changes, or execution of B1-R1280.

## 2. Frozen references

| Item | Reference |
|---|---|
| Dataset freeze | `materialized_8_tiles_v2` |
| Freeze manifest SHA-256 | `444eb606500e36843b5aac85794265830d84dbfa8d1a150b23545efd042c8c0b` |
| B0 native report | `B0_NATIVE_20261208T033259Z` |
| Prediction batch | `B0_NATIVE_INFERENCE` |
| Model name | `yolo11n-b0` |
| Model SHA-256 | `10cbbb1932a727323350d21a53f07455fa22ace7d1d3a6d37a205965c92d5207` |
| Source revision recorded in B0 manifest | `8327fc38518a5cf2b88da55ddd5521347bc94600` |
| Evaluation images | `18595_247720`, `24374_250058` |
| Test split | Must not be accessed |

The model digest and freeze digest must be recomputed from the actual files before any reproduction. A matching digest establishes byte identity, not historical provenance.

## 3. B0 published reference values

Operating point and aggregate values:

- Inference confidence floor: 0.001.
- Operating confidence threshold: 0.25.
- NMS IoU: 0.70.
- Maximum detections: 3000.
- Input size recorded in the native B0 configuration: 1024.
- Ground-truth instances across the two validation images: 237.
- Predictions at confidence >= 0.25: 247.
- TP / FP / FN at IoU >= 0.50: 175 / 72 / 62.
- Precision: 0.7085020243.
- Recall: 0.7383966245.
- F1: approximately 0.72314.
- mAP@0.50: 0.7053896525.
- mAP@0.50:0.95: 0.3937753053.

Published AP vector by IoU threshold:

| IoU | AP |
|---:|---:|
| 0.50 | 0.7053896525 |
| 0.55 | 0.6959 |
| 0.60 | 0.6780 |
| 0.65 | 0.6355 |
| 0.70 | 0.5265 |
| 0.75 | 0.3813 |
| 0.80 | 0.2296 |
| 0.85 | 0.07395 |
| 0.90 | 0.01151 |
| 0.95 | 0.000099 |

The rounded entries above are a diagnostic transcription. The exact, unrounded ten-element vector must be read from the original B0 artifact before applying the equivalence tolerance. The reported mean of the ten APs is approximately 0.3938.

Per-image operational counts supported by the payload and matching output:

| Image | GT | Predictions >= 0.25 | TP | FP | FN |
|---|---:|---:|---:|---:|---:|
| 18595_247720 | 48 | 91 | 38 | 53 | 10 |
| 24374_250058 | 189 | 156 | 137 | 19 | 52 |
| **Total** | **237** | **247** | **175** | **72** | **62** |

These are two validation images only. They do not estimate between-image or between-field generalization.

## 4. Read-only evaluator recovery

Inspect only existing evidence. Do not edit notebooks or source artifacts during recovery.

### 4.1 Notebook and run provenance

- Locate the exact notebook(s) used for B0 inference, including Drive notebook backups and revision history where available.
- Inspect executed notebook cells and execution order, not only the current saved source cells.
- Locate the run's original JSON/CSV metrics, Ultralytics `args.yaml`, logs and environment capture.
- Record notebook path, file SHA-256, revision/version identifier, run ID and any execution timestamps.
- Do not infer that a notebook was used merely because its filename or contents resemble the run.

### 4.2 Runtime and inference configuration

Recover and record the exact versions used for the B0 inference run: Python, Ultralytics, PyTorch, CUDA, NumPy and pycocotools (if present). Also record device, `imgsz`, `conf`, `iou`, `max_det`, `half`, `batch`, `rect`, `augment`, `agnostic_nms`, class filters and any image preprocessing.

The previously observed environment (Ultralytics 8.4.230, PyTorch 2.14.1+cu130, CUDA 13.0, Tesla T4) belongs to a recorded Colab environment, but must not be attributed to the B0 inference run unless the run evidence confirms it.

### 4.3 Inputs and hashes

Compute SHA-256 for the exact two inference images and their GT label files. Record dimensions, file paths, class mapping and annotation parsing rules. Verify that the GT used by the reproduction is byte-identical to the GT used by B0. Do not read or hash test-split files as part of this work.

### 4.4 Evaluator signatures

Inspect metrics artifacts for Ultralytics-specific fields such as `maps`, `ap_class_index`, `results_dict`, `metrics/mAP50(B)` and `metrics/mAP50-95(B)`. Their presence is evidence of a possible Ultralytics `DetMetrics` path, not proof by itself that `model.val()` produced the published report.

## 5. Functional reproduction candidates

Using the exact B0 prediction payload (2,885 postprocessed predictions) and exact two-image GT, implement isolated candidate evaluators. Do not overwrite or mutate B0 payloads or reports.

1. **Ultralytics validation path:** only if its version, preprocessing, NMS and metric configuration can be reconstructed. Compare its ten AP values and operating-point counts.
2. **Ultralytics-style matching/AP:** confidence-ranked predictions, one-to-one GT matching at each IoU threshold, the same class aggregation, precision-recall interpolation and 101-point AP integration used by the relevant Ultralytics version.
3. **COCO/pycocotools path:** only after mapping predictions and GT into the COCO schema with documented category and image IDs; record maxDets, area ranges and all evaluator parameters.

For every candidate, save the implementation/version identity, configuration, input hashes, exact ten-element AP vector, aggregate mAP, and per-image TP/FP/FN at confidence 0.25 and IoU 0.50.

Do not assume these candidates are interchangeable. Confidence ordering, tie handling, duplicate matching, class aggregation, recall interpolation, max detections and area filtering can change AP.

### 5.1 Equivalence criterion

Functional equivalence is established only if all of the following hold:

- Absolute difference from the exact published AP is <= 0.00005 at **each of the ten IoU thresholds**.
- TP, FP and FN at confidence 0.25 and IoU 0.50 match exactly for each image and globally.
- Prediction and GT input identities match by SHA-256.
- All preprocessing, class handling and filtering differences are documented and resolved.

If this passes, the conclusion must be worded **“functional equivalence demonstrated for the reproduced protocol”**. Do not claim that the original evaluator source code was recovered unless its actual source and execution provenance were found.

If no candidate passes, do not tune a candidate until it matches by arbitrary changes. Freeze a separately named **B0-R** re-evaluation with its own protocol, outputs and hashes. Compare future experiments against B0-R only; retain original B0 unchanged.

## 6. Count discrepancy: 267 versus 247

Existing evidence supports 247 as the operational count at confidence >= 0.25:

- Native payload: 2,885 postprocessed predictions; 91 for `18595_247720` and 156 for `24374_250058` at score >= 0.25.
- Matching output: 247 total, with the per-image TP/FP/FN table in Section 3.
- Pixel-to-UTM audit and deployed geospatial API: 247 mapped predictions; IDs, centers and coordinates matched in the independent comparison.

A separate native integration report lists 103 and 164 per image (267 total). This conflicts with the payload-supported operating-point count.

Required investigation, read-only:

1. Sweep confidence thresholds over the saved payload and report per-image counts, including whether any common threshold or per-image filter produces exactly 103 and 164.
2. Inspect the integration report's threshold fields, payload/run IDs, timestamps, source hashes and any filtering or truncation logic.
3. Determine whether 267 can be reproduced from the same payload under an explicitly documented filter.
4. If not, classify the cause as unresolved or likely cross-run/filter provenance; do not invent a cause.

Create an append-only erratum recording artifact path, artifact SHA-256, exact count, filter/threshold, run identifiers, supporting evidence and cause status. Do not edit original JSON reports. Until the discrepancy is resolved, use 247 as the supported operational count and disclose the 267 discrepancy in research documentation.

## 7. Checkpoint evidence conflict

Known evidence:

- The initial checkpoint path recorded by the execution report points into a SWARM backup.
- Its recorded SHA-256 is `0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1`.
- The execution report's initial and final parameter SHA fields both contain the SHA-256 of an empty byte string (`e3b0c442...`). These fields are invalid instrumentation outputs and are not evidence of unchanged parameters.
- Direct checkpoint comparison reports 256 tensors, 250 shape-compatible, six shape mismatches, 249 changed tensors, 2,603,705 changed elements, maximum absolute delta 0.0439453 and mean absolute delta 0.0082263. Its verdict is `B0_SAVED_PARAMETER_UPDATES_CONFIRMED`.
- The execution instrumentation reports 60 optimizer-step calls, 56 with parameter changes and four without; its counters may be cumulative by stage. The aggregate values (14,279 changed parameter tensors and 145,867,020 changed elements) must be interpreted only after inspecting the instrumentation's counting semantics.

Required follow-up:

1. Recompute and verify the initial, best and last checkpoint hashes.
2. Compare the initial checkpoint SHA against the official source `yolo11n.pt` and available SWARM checkpoint files, recording exact file hashes and provenance. Do not infer source from a filename.
3. Record tensor names, dtype, shapes, EMA/model selection path and whether the compared object is `model`, `ema` or another state dictionary. Account for possible FP16 EMA storage in Ultralytics `best.pt`.
4. Inspect the instrumentation implementation to determine whether counters count per optimizer step, per tensor per step, or unique tensors/elements across the full run.
5. Record each claim with source, method, evidence strength and limitation.

Current provenance wording: **“Checkpoint identity is confirmed by SHA-256; historical origin is not verified.”** Direct checkpoint comparison currently supports saved parameter updates relative to the recorded initial file. The empty SHA fields cannot negate or confirm that result.

## 8. B1 protocol gates

B1-R1280 remains blocked until every gate below is documented as PASS.

- [ ] Exact B0 checkpoint and dataset freeze hashes recomputed and verified.
- [ ] Exact two validation image and GT hashes verified.
- [ ] Functional evaluator equivalence demonstrated, or a separately frozen B0-R baseline established.
- [ ] Exact B0 runtime versions and inference settings recovered or explicitly declared unrecoverable; no silent substitution.
- [ ] Append-only erratum for 267 versus 247 created before publication of B1 results.
- [ ] B1 hypothesis, primary/guardrail metrics, tolerances and decision rules pre-registered and hashed.
- [ ] A fresh, isolated R1024 control implementation is ready; only `imgsz` may differ from R1280.
- [ ] Two R1024 runs quantify repeatability/non-determinism and meet pre-registered tolerances.
- [ ] R1024 reproduces the B0 payload to the pre-registered criterion (suggested starting criteria: >=99% of operating-point detections matched with IoU >=0.99 and absolute confidence difference <=0.005; these are proposals, not yet approved thresholds).
- [ ] Raw predictions, configuration, runtime manifest and file-access log are saved in a new immutable run directory.
- [ ] Test split is not accessed; log evidence must support this claim.
- [ ] Payload, evaluator output and matching report agree.

A failure at any gate invalidates the controlled B1 comparison. Return to evaluator/input recovery; do not proceed by relaxing tolerances after seeing the result.

## 9. Interpretation of 1280

The source tiles are 1024 × 1024 pixels. Passing them to a 1280 input is a 1.25× upsampling operation. It creates no new source pixels or spatial information. Any observed change measures model sensitivity to input scaling, interpolation and internal feature-map behavior—not acquisition of higher ground resolution.

Describe the experiment as **input-scale / upsampling ablation (1024 vs 1280)**, not as higher-resolution imagery.

## 10. Analysis to add after evaluator equivalence

For a scientifically useful follow-up, report at least:

- AP50, AP75 and AP50:95, plus per-image AP/PR where meaningful.
- AP/recall by object-size and local-density strata.
- TP IoU distribution, center error in pixels and converted ground units, log width/height error and size bias.
- Error taxonomy: localization, duplicate, background/false positive and missed object.
- Per-image count error and absolute count error.
- Center-distance matching as a complementary agronomic count measure, clearly separated from box-IoU AP.
- Spatial block bootstrap with the explicit limitation that two images do not estimate between-image/field variability.
- Sensitivity of high-IoU AP to thin, tiny or sub-pixel GT boxes.

The validation set was also used in model selection. Reusing it for resolution selection introduces adaptive-selection optimism. A positive result on these two images supports the hypothesis only for this limited sample and must be replicated on additional held-out validation tiles before it motivates training changes.

## 11. Current decision

**B1-R1280: NOT AUTHORIZED YET.**

Next permitted action: read-only recovery of the B0 notebook/evaluator/runtime evidence, followed by isolated functional reproduction and append-only evidence records. No training, test-split access, dataset mutation, original artifact replacement or production change is authorized by this document.


## 12. Append-only evidence update — payload/matching reconciliation (2026-12-10)

**Status:** PASS for prediction identity reconciliation and geometric matching reproduction. **Evaluator/AP functional equivalence remains PENDING.** B1-R1280 remains blocked.

### 12.1 Frozen source artifacts

| Artifact | SHA-256 |
|---|---|
| `B0_VYRA_INTEGRATION/B0_NATIVE_ARTIFACT_PAYLOAD.json` | `079be9290eba5190b86e5ba3828edc32f88e21aeb68ddb7dfd5bd7a18e00abe1` |
| `B0_ONE_TO_ONE_MATCHING_RECONSTRUCTION/B0_ONE_TO_ONE_MATCHING_REPORT.json` | `cd04f56c68a2dbbec6258fedb10569b9fadd1a2d59d49504c398a0b765a0745a` |

Both artifacts were read without modification. The payload contains 2,885 predictions. Applying the stored score threshold `>= 0.25` yields exactly 247 predictions (91 for `18595_247720`, 156 for `24374_250058`).

### 12.2 Operating-point reconciliation

The payload and matching report agree exactly:

- GT: 237
- Predictions at confidence >= 0.25: 247
- TP / FP / FN at IoU >= 0.50: 175 / 72 / 62
- Precision: 0.708502024291498
- Recall: 0.7383966244725738
- F1 in matching report: 0.7231404958677686

Per image:

| Image | GT | Predictions >= 0.25 | TP | FP | FN |
|---|---:|---:|---:|---:|---:|
| 18595_247720 | 48 | 91 | 38 | 53 | 10 |
| 24374_250058 | 189 | 156 | 137 | 19 | 52 |
| **Total** | **237** | **247** | **175** | **72** | **62** |

### 12.3 Prediction ID and geometry reconciliation

The matching report uses IDs with prefix `B0-FORENSIC-MAXDET3000`, while the native payload uses `B0_NATIVE_INFERENCE`. Literal ID intersection is therefore zero and must not be used as the sole identity test.

A read-only score reconciliation found that all 175 matching true-positive records have exactly one payload candidate on the same image with an identical score at tolerance `1e-6`: 175/175; no unmatched or ambiguous score candidates.

The corresponding GT files were resolved from the frozen validation split at `artifacts/exp001a/materialized_8_tiles_v2/labels/val`, with images from its `images/val` directory. Recalculation of the 175 recorded IoUs from the payload prediction boxes and frozen GT boxes reproduced every value at tolerance `1e-5`: **175/175 exact**, maximum absolute IoU difference `0.0`; zero ambiguous matches, missing files or invalid GT indices.

This establishes geometric consistency of the 175 matched prediction/GT pairs across the two artifacts despite the differing prediction ID prefixes. It does not independently establish the identity of the 72 unmatched false-positive records, nor does it reproduce the AP integration protocol.

### 12.4 Exact published AP vector recovered from payload

| IoU | AP |
|---:|---:|
| 0.50 | 0.705389652539104 |
| 0.55 | 0.6959187667099751 |
| 0.60 | 0.6779807139065464 |
| 0.65 | 0.6354722632978528 |
| 0.70 | 0.526506934595694 |
| 0.75 | 0.3813286568795736 |
| 0.80 | 0.22959560583913688 |
| 0.85 | 0.07394835173585308 |
| 0.90 | 0.011513097565029209 |
| 0.95 | 0.00009900990099009902 |

The vector's mean is consistent with the reported mAP@0.50:0.95 of approximately 0.3937753053. The vector has been recovered, not independently reproduced by a candidate evaluator.

### 12.5 Integrity and decision

The matching report's integrity fields state `training=false`, `inference=false`, `checkpoint_modified=false`, and `test_split_accessed=false`. The reconciliation cells were read-only; no model execution, training, checkpoint modification or test-split access was performed during this update.

**Decision:** close the payload-to-matching count, score and matched-box geometry reconciliation as PASS. Keep the evaluator/AP reproduction gate OPEN. Next technical action: reproduce the ten AP values using a documented candidate evaluator against the exact payload and frozen validation labels; require absolute error <= `5e-5` at every IoU threshold and exact per-image/global TP/FP/FN before declaring functional equivalence. R1024 repeatability control remains subsequent to that gate. B1-R1280 is still NOT AUTHORIZED.
