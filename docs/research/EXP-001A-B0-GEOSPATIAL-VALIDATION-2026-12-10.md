# EXP-001A — independent geospatial validation of B0 (2026-12-10)

**Status: PASS — validation completed against the frozen EXP-001A inputs and the deployed API.**

## Scope

This audit validates the spatial provenance chain for the 247 B0 detections at the operating confidence threshold of 0.25. It is an integration and coordinate-consistency validation, not a new model evaluation and not evidence of agronomic accuracy or model generalization.

## Frozen identities

- Experiment: `EXP-001A`
- Dataset: `materialized_8_tiles_v2`
- Dataset manifest SHA-256: `444eb606500e36843b5aac85794265830d84dbfa8d1a150b23545efd042c8c0b`
- B0 model: `yolo11n-b0`
- Model SHA-256: `10cbbb1932a727323350d21a53f07455fa22ace7d1d3a6d37a205965c92d5207`
- Inference batch: `B0_NATIVE_INFERENCE`
- Operating confidence threshold: `0.25`
- CRS: `EPSG:32632`

## Validation results

### 1. Source-raster geometry — PASS (8/8 tiles)

The eight absolute source windows were reopened against the original GeoTIFFs. For every tile, checks passed for CRS, window bounds, 1024 × 1024 dimensions, source affine transform, recalculated bounds, materialization bounds and nominal 5 mm pixel resolution.

### 2. Materialized image correspondence and orientation — PASS (8/8 tiles)

The materialized JPEGs were compared against the corresponding source raster windows. Normal orientation was the best match for all eight tiles; no rotation or flip was indicated.

- MAE range: 1.468–1.930 intensity levels (0–255 scale).
- Per-channel RGB correlation range: approximately 0.99382–0.99861.
- Tiles requiring review: none.

The nonzero MAE is consistent with JPEG encoding differences; this check is used to verify correspondence and orientation, not lossless equality.

### 3. Independent pixel-to-UTM calculation — PASS (247/247 detections)

The B0 payload contained 2,885 raw predictions; 247 met the configured operating threshold of 0.25. The audit recalculated each bounding-box center from `bbox_xyxy` and applied the complete tile affine transform.

- Recalculated detections: 247.
- Invalid/out-of-bounds boxes: 0.
- Coordinates outside their tile bounds: 0.
- Distribution: 91 detections on `18595_247720`; 156 on `24374_250058`.
- CRS: EPSG:32632.

The audit JSON was saved in the Colab Drive workspace at:

`artifacts/exp001a/B0_PIXEL_TO_UTM_AUDIT.json`

### 4. Deployed API versus independent calculation — PASS

The deployed endpoint `GET /api/geospatial` returned HTTP 200. All comparison checks passed:

- API features: 247; API detections: 247.
- Prediction IDs: exact match; no missing or extra IDs.
- Pixel centers: maximum absolute difference 0 px.
- UTM coordinates: maximum absolute difference 0 m.
- Operating threshold and per-tile distribution: exact match.
- CRS: EPSG:32632.

The backend implementation applies the same full affine transform to the continuous center of each image-space bounding box. The live response was independently compared with the separately recalculated audit records.

## Conclusion

For these eight frozen tiles and the 247 B0 operating-point detections, the source-window geometry, JPEG orientation, pixel-to-map calculation and deployed API output are mutually consistent. The spatial integration path is validated for this B0 sample.

## Boundaries and remaining limitations

- The B0 evaluation still covers only two validation images; these spatial checks do not establish model generalization.
- Coordinate consistency does not establish agronomic correctness, field-survey accuracy or suitability for operational decisions.
- The manifest's original provenance status remains a record of how it was initially produced. This independent audit adds verification evidence without rewriting the frozen dataset or manifest.
- The API comparison validates the currently deployed endpoint and the exact response observed during this audit; deployment changes should trigger a new integration check.
- The test split was not accessed and no model training was performed during this validation.

## Reproducibility artifacts

- Local audit output: `artifacts/exp001a/B0_PIXEL_TO_UTM_AUDIT.json` (Colab Drive).
- Source GeoTIFF inventory, geometric comparison, orientation comparison and API response comparison were executed read-only.
- No model, checkpoint, source raster, frozen dataset image/label, or original geospatial manifest was modified.
