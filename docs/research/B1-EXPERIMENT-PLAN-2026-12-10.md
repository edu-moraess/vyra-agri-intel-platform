# B1 — controlled input-scale experiment

**Status:** BLOCKED — evaluator equivalence and R1024 control not yet demonstrated.  
**Date:** 2026-12-10  
**Reference:** B0 native inference report `B0_NATIVE_20261208T033259Z`.

> Governing protocol: [B0 evaluator reproduction and evidence reconciliation](B0-EVALUATOR-REPRODUCTION-AND-EVIDENCE-RECONCILIATION-2026-12-10.md). This document must be read together with that protocol. B1 is not authorized until every gate in Section 8 passes.

## Why this experiment

The EXP-001A validation labels contain small maize objects, approximately 30 × 30 pixels in the 1024 × 1024 tiles. B0 reports mAP@50 = 0.7054 and mAP@50–95 = 0.3938. The gap between these metrics makes localization quality a useful research target.

## Hypothesis

Changing the model input from 1024 to 1280 may alter the detector's sensitivity to object scale and localization of small plants, potentially changing mAP@50–95 without materially reducing precision or recall.

**Terminology:** 1280 is a 1.25× upsampling of 1024 × 1024 source tiles. It adds no source pixels or spatial information. The experiment is an **input-scale / upsampling ablation**, not an increase in source-image ground resolution.

## Experiment design (proposed; not authorized yet)

- Model checkpoint: exact B0 model, SHA-256 `10cbbb1932a727323350d21a53f07455fa22ace7d1d3a6d37a205965c92d5207`.
- Dataset: frozen EXP-001A `materialized_8_tiles_v2`; do not modify it.
- Evaluation images: same two validation images used by B0.
- Test split: do not access.
- R1024 control and R1280 treatment: same code and evaluator; only `imgsz` may differ.
- Inference settings to recover and hold constant: confidence floor 0.001, operating confidence 0.25, NMS IoU 0.70, max_det 3000, plus exact B0 preprocessing, precision, batching and runtime settings.
- Training: none.
- Output: separate immutable run directories; never overwrite B0 artifacts.

## Mandatory gates before any execution

1. Recover the B0 notebook/run provenance and exact runtime/inference configuration.
2. Demonstrate functional evaluator equivalence against the exact ten published AP values (absolute delta <= 0.00005 at each IoU threshold) and exact per-image/global TP/FP/FN at confidence 0.25 and IoU 0.50; otherwise establish a separate immutable B0-R baseline.
3. Recompute checkpoint, dataset freeze, image and GT hashes.
4. Resolve or formally record the 267-versus-247 discrepancy in an append-only erratum before publishing B1 results. The supported operating count remains 247.
5. Pre-register hypothesis, primary/guardrail metrics, tolerances and decision rules; hash the preregistration before running.
6. Run a fresh R1024 control twice to measure non-determinism. It must reproduce B0 within the pre-registered tolerance. Suggested initial tolerance: >=99% of operating-point detections matched at IoU >=0.99 and absolute confidence difference <=0.005; this is a proposal and must be fixed before seeing results.
7. Save raw predictions, runtime/config manifest and file-access log in new immutable directories.
8. Confirm no test-split access and no mismatch between payload and matching report.

Any failed gate blocks B1. Do not relax tolerances after seeing results.

## Metrics and analysis

Primary metric: mAP@50–95. Guardrails: mAP@50, precision and recall at the fixed 0.25 operating threshold. Report paired changes, per-image results, TP/FP/FN, AP75, size/density strata, TP IoU, center and box-size error, localization/duplicate/background/missed-object categories, per-image count error, and a spatial block bootstrap with the limitation that two images do not estimate between-image variability.

The validation images were also used in model selection. Any apparent improvement is exploratory and limited to these two images; replicate on additional held-out validation tiles before changing training.

## Decision framework (to be pre-registered)

- Control fails: comparison invalid; return to evaluator/input recovery.
- Positive paired effect with stable guardrails: hypothesis supported only on the two-image sample; replicate before any training change.
- Neutral/uncertain effect: do not claim input scale is the bottleneck; inspect GT and localization errors.
- Negative effect: retain 1024 and record scale sensitivity.

No training run, production change, dataset modification or test-split access is authorized by this plan.

## Frozen baseline references

- B0 model SHA-256: `10cbbb1932a727323350d21a53f07455fa22ace7d1d3a6d37a205965c92d5207`
- Dataset freeze manifest SHA-256: `444eb606500e36843b5aac85794265830d84dbfa8d1a150b23545efd042c8c0b`
- B0 run ID: `B0_NATIVE_20261208T033259Z`
- Prediction batch ID: `B0_NATIVE_INFERENCE`
