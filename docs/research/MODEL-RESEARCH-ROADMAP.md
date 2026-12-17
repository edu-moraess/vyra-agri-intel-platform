# VYRA Agri-Intel — Model Research Roadmap

## Current position
The platform integration and B0 detection baseline are documented separately. The current research line adds five-band semantic segmentation through EXP-005.9 and train/validation diagnostic inference through EXP-005.10A. Their artifacts remain frozen reference evidence.

## Phase A — Evidence consolidation (documented)
- Preserve checkpoint, report, CSV, masks and dataset versions.
- Consolidate three independent audits.
- Distinguish validation estimates from train+validation descriptive metrics.
- Document uncertainty and provenance gaps.

## Phase B — EXP-005.11 read-only diagnostics (proposed; not started)
- Reconcile metric scope, confusion matrix and pixel counts.
- Audit scene grouping and split independence.
- Inspect annotation semantics and quality.
- Verify five-band channel mapping, normalization and registration.
- Localize errors by scene, class and object.
- Protect crop-vs-weed recognition as an explicit agronomic constraint.

## Phase C — Controlled experiment proposals (not authorized)
Only after Phase B review:
1. Reproduce the baseline under a declared protocol.
2. Test sampling strategies.
3. Test smoothed class weighting.
4. Test loss variants independently.
5. Test multispectral augmentation blocks.
6. Test training schedule and decoder/resolution.
7. Consider alternative backbones only if evidence supports the added complexity.

Each proposal must state hypothesis, single changed factor, fixed controls, seeds, metrics, resource budget, risks and acceptance criteria before execution.

## Phase D — Independent final evaluation
- Lock model-selection protocol before touching TEST.
- Keep TEST sealed during development.
- Evaluate the selected candidate once on TEST and report uncertainty and class-level failure modes.
- No production-readiness claim without broader external/field validation.

## Spatial and geospatial engineering guardrails
- Preserve CRS, affine transforms, pixel-to-world conventions and source provenance.
- Verify all geospatial sidecars against source rasters before operational use.
- Maintain links between selected spatial grid cells, zoomed detail and original scene coordinates.
- Keep original imagery, spectral bands, masks, instances and inference layers independently inspectable.
- Any spatial resampling must preserve and document transform semantics.
- Report spatial accuracy separately from semantic segmentation quality.

## Product maturity
The platform is a research console and experimental intelligence system. It must not present model scores as agronomic recommendations or operational certainty. Authentication, tenant isolation, data governance and field validation remain separate product gates.
