# B1 — controlled resolution experiment

**Status:** planned; not executed.  
**Date:** 2026-12-10  
**Reference:** B0 native inference report `B0_NATIVE_20261208T033259Z`.

## Why this experiment

The EXP-001A validation labels contain small maize objects, approximately 30 × 30 pixels in the 1024 × 1024 tiles. B0 reports mAP@50 = 0.7054 and mAP@50–95 = 0.3938. The gap between these metrics makes localization quality a useful target for the next controlled experiment.

## Hypothesis

If the B0 model is evaluated at a higher input resolution (1280 rather than 1024), the additional spatial detail may improve localization of small plants and increase mAP@50–95 without materially reducing precision or recall.

This is a hypothesis, not an expected or guaranteed improvement.

## Experiment B1-R1280

This first step is an inference-only resolution ablation, not a training run.

- Model checkpoint: exact B0 model, SHA-256 `10cbbb1932a727323350d21a53f07455fa22ace7d1d3a6d37a205965c92d5207`.
- Dataset: frozen EXP-001A `materialized_8_tiles_v2`; do not modify it.
- Evaluation images: the same two validation images used by B0.
- Test split: do not access.
- Input size: 1280.
- Confidence threshold: 0.25 for operating-point precision/recall and TP/FP/FN.
- IoU matching: >= 0.50 for operating-point counts.
- AP protocol: retain the same evaluator, IoU thresholds, matching, class handling and aggregation as B0.
- All other inference settings: identical to B0.
- Training: none.
- Output: separate run directory and immutable JSON report; do not overwrite B0 artifacts.

## Mandatory preflight

Before execution, recover and verify the exact B0 inference configuration and evaluator version. Confirm that B0 used 1024 input pixels; if not, revise this comparison rather than claiming a controlled resolution ablation. Verify the checkpoint digest and the frozen dataset manifest SHA-256:

`444eb606500e36843b5aac85794265830d84dbfa8d1a150b23545efd042c8c0b`.

If any digest or input identity differs, stop.

## Decision rule

Compare B1-R1280 against B0 on the same two validation images:

- mAP@50–95 is the primary localization metric.
- mAP@50, precision and recall are guardrail metrics.
- Report absolute and relative metric changes, TP/FP/FN, per-image metrics and inference settings.
- Do not select a confidence threshold using the validation set and then present it as an unbiased final estimate. Keep the operating threshold at 0.25 for this comparison.
- If localization improves while precision/recall remain reasonably stable, use 1280 as the candidate input size for a subsequent controlled fine-tuning experiment.
- If results are neutral or worse, retain 1024 and investigate error categories before changing training.

No numeric success target is asserted from this two-image validation sample.

## Follow-on training experiment (not authorized by this plan)

Only after the inference ablation and review of B0 error cases, define B1 fine-tuning. Keep the frozen split and seed; change one meaningful training factor at a time. Preserve the B0 checkpoint and all B0 reports. Do not use the test split for iterative tuning.

## Evidence boundaries

The B0 report is an experimental result on two validation images, not evidence of generalization or production readiness. This plan does not validate geospatial sidecar alignment against source rasters, does not perform agronomic diagnosis, and does not authorize changes to the dataset, checkpoint, production service or `main`.
