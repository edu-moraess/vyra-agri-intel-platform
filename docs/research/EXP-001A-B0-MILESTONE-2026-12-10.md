# EXP-001A / B0 — milestone record (2026-12-10)

## Status

The VYRA Agri-Intel platform has reached a verified experimental integration milestone. The deployed application can load the B0 report, predictions, validation images and geospatial sidecar from private object storage, and the frontend renders both inference and geospatial workspaces.

This record documents an integration/evaluation result. It does not establish model generalization, agronomic diagnosis, or production readiness.

## Frozen experiment inputs

- Experiment: `EXP-001A`
- Dataset: controlled freeze `materialized_8_tiles_v2`
- Dataset manifest SHA-256: `444eb606500e36843b5aac85794265830d84dbfa8d1a150b23545efd042c8c0b`
- Dataset: 8 tiles, 1,412 labeled instances, one class (`maize_plant`)
- Split: train 4 tiles, validation 2 tiles, test 2 tiles
- Freeze remains unchanged; no source or dataset files were modified for this milestone.

## B0 evaluation snapshot

- Report run ID: `B0_NATIVE_20261208T033259Z`
- Model: `yolo11n-b0`
- Model SHA-256: `10cbbb1932a727323350d21a53f07455fa22ace7d1d3a6d37a205965c92d5207`
- Operating confidence threshold: `0.25`
- Validation ground truth: 237
- Predictions at operating threshold: 247
- TP / FP / FN at IoU >= 0.50: 175 / 72 / 62
- Precision: 0.7085
- Recall: 0.7384
- mAP@50: 0.7054
- mAP@50–95: 0.3938

The evaluation covers the two validation images only. The test split was not accessed and no training was executed to produce this report. These values are an integration/evaluation snapshot, not evidence of generalization.

## Platform and spatial integration

- Backend health: `operational_status=verified`; integrity checks passed, including the eight geospatial tile records.
- API paths verified: health, overview, image listing, predictions and geospatial data.
- Validation imagery available: `18595_247720` and `24374_250058`.
- Frontend browser check: Inference Explorer rendered validation imagery and detections; Geospatial Workspace rendered EPSG:32632, eight tiles and 247 mapped detections.
- Spatial sidecar distribution: 156 mapped detections on `24374_250058`, 91 on `18595_247720`, zero on the remaining six tiles.
- Private artifact storage: Tigris S3-compatible bucket; runtime hydration validates manifest entries, object sizes and SHA-256 before publishing the cache. Application startup completed after the storage diagnostic. The deployment logs did not emit an explicit six-object hydration count.

The JPEG tiles do not contain embedded georeferencing; spatial coordinates are supplied by a derived sidecar. After this milestone was drafted, an independent audit reopened the original GeoTIFFs and verified all eight source windows, affine transforms and bounds. Pixel comparison identified the normal orientation as the best match for all eight JPEG tiles (MAE 1.468–1.930; RGB channel correlations approximately 0.99382–0.99861). The audit then recalculated all 247 detections at confidence >= 0.25 and compared them against the deployed `/api/geospatial` response: 247/247 IDs matched, with zero pixel-center or UTM-coordinate difference. Full results: [independent geospatial validation](EXP-001A-B0-GEOSPATIAL-VALIDATION-2026-12-10.md).

## Provenance caveat

The overview/manifest run ID is `B0_NATIVE_20261208T033259Z`; prediction records use batch ID `B0_NATIVE_INFERENCE`. The model digest matches, but the relationship between these identifiers still requires reconciliation against source provenance. Do not rewrite either identifier without evidence.

## Decisions and next research phase

1. Preserve B0 model, report, predictions, manifest and metrics as the immutable comparison baseline.
2. Move primary effort from deployment checks to model diagnosis and controlled experimentation.
3. Analyze false positives/negatives, localization quality, object scale and per-image behavior.
4. Define one falsifiable B1 hypothesis grounded in the frozen dataset and observed small-object characteristics.
5. Keep the same dataset split, seed and evaluation protocol when comparing B1 with B0; report precision, recall, mAP@50, mAP@50–95 and error breakdowns.
6. Do not access the test split for iterative tuning. Reserve it for a later, controlled final evaluation.
7. Expand into broader botanical/agronomic interpretation and multimodal geospatial-temporal inputs only after the detection baseline is better understood.

## Scope and exclusions

- No training was performed as part of this milestone.
- No test data was accessed.
- No dataset/source artifacts were changed.
- No credentials or private keys are recorded here.
- Independent geospatial validation subsequently passed for all eight frozen tiles and all 247 B0 operating-point detections; see the linked validation report.
- Authentication, tenant isolation and production authorization remain outside this milestone.
