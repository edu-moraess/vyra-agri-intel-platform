# VYRA Agri-Intel — Independent Audit Synthesis
**Experiments:** EXP-005.9 / EXP-005.10A  
**Date of source experiments and audits:** 2026-12-17  
**Scope:** documentary synthesis; no training, inference, dataset mutation, checkpoint mutation, TEST access, or production-readiness claim.

## 1. Executive decision
Three independent reviews (DeepSeek, Manus and Claude) converge on a disciplined next step: preserve the current checkpoint and evidence, resolve evaluation/data traceability, diagnose class- and scene-level failure modes, and only then authorize controlled experiments. No architecture replacement or immediate retraining is justified by the supplied evidence alone.

## 2. Frozen reference artifacts
- EXP-005.9 best checkpoint: `642a4cd8ce775112cc237901a533c087c782280e2bafa4dd8c85c63bf8107352`
- EXP-005.9 report SHA-256: `3e73e5f1f9bbc0ca5efeca93fb2f0c3c9261162ae3ac29b72c58ccfa837a1559`
- EXP-005.10A report SHA-256: `388b68b6516c3329f2ba9ad9f3479bb640f13781e6fd5d15703587bbeb320fa3`
- EXP-005.10A CSV SHA-256: `834750a0d5cf09bd14cae5798a5aec5b47c241b449b1975de181e532a424c030`
- EXP-005.10A references the exact EXP-005.9 checkpoint SHA above.
- Source dataset: WeedsGalore, five channels (R, G, B, NIR, RE); 156 scenes; train=104, validation=26, test=26 as recorded in the project context. TEST was not loaded or used in these experiments.

These hashes are recorded as supplied experiment evidence; this documentation commit does not independently recalculate hashes from Drive artifacts.

## 3. Shared findings
1. The model has learned useful foreground structure: EXP-005.9 reports validation FG mIoU 46.7917%, compared with B1 baseline 19.2945% (+27.4972 percentage points). The exact B1 protocol remains insufficiently specified in the audit brief.
2. Generalization is uneven. EXP-005.10A reports train FG mIoU 62.6332% and validation 46.7851%, a 15.8481 pp gap. This is evidence of a train/validation performance gap, not proof of classical overfitting or its cause.
3. Maize and amaranth are materially stronger than the other foreground classes. Validation IoUs from the confusion matrix: maize 72.8551%, amaranth 70.5906%, barnyard_grass 36.3755%, quickweed 38.9793%, weed_other 15.1251%.
4. Quickweed has the largest train-validation gap (~28.4 pp) and is under-predicted (predicted/GT ~0.81 in the Claude calculation).
5. Weed_other is weak on both train and validation (train IoU ~36.60%, validation ~15.13%); investigate semantic heterogeneity, annotation consistency and visual/spectral separability before assuming class weighting is the remedy.
6. Barnyard_grass has material omission to background and a train/validation gap; object morphology, resolution, annotation edges and scene distribution are plausible factors, not proven causes.
7. The confusion matrix shows agronomically important maize↔amaranth confusion. Any future improvement must report this trade-off explicitly and must not silently sacrifice crop recognition to increase weed recall.
8. Class weights, loss functions, sampling, augmentation, training schedule and architecture changes must be tested as controlled ablations, changing one meaningful factor at a time.

## 4. Complementary contributions
### DeepSeek
- Strong class-wise diagnosis and caution against changing class weights without the actual loss configuration and training distribution.
- Encourages data/mask/generalization diagnosis before architecture changes.
- Suggests controlled comparisons of CE+Dice, Focal and Tversky-family losses; these remain hypotheses, not expected gains.

### Manus
- Identifies the apparent factor-five difference between the EXP-005.10A all-scene pixel count (46,800,000) and the validation confusion matrix total (9,360,000).
- The arithmetic is consistent with different scopes: 130 train+validation scenes × 360,000 pixels = 46,800,000; 26 validation scenes × 360,000 pixels = 9,360,000. The matrix is therefore consistent with validation-only scope, not an all-split matrix. Confirm exact per-scene raster dimensions and evaluation implementation before treating this as fully reconciled.
- Recommends auditing labels, band registration and class semantics before model complexity.

### Claude
- Highlights checkpoint selection on the same validation set used for reporting, creating potential selection optimism of unknown magnitude.
- Recommends grouped validation by scene/date where appropriate, multiple seeds and scene-level bootstrap intervals; feasibility depends on the actual grouping metadata and must not introduce spatial/temporal leakage.
- Adds explicit risk analysis for rare-class variance, band normalization/initialization, crop-vs-weed confusion and controlled ablations.
- Provides a staged experimental order from protocol/data integrity through sampling/losses and only later architecture.

## 5. Numerical and methodological cautions
- EXP-005.9 training report: best validation FG mIoU 46.7917%.
- EXP-005.10A validation confusion-matrix recomputation: FG mIoU 46.7851%.
- Difference: 0.0066 percentage points. It is numerically small but must be traced to metric aggregation, precision, transforms, deterministic settings or implementation differences. Do not silently collapse the two values.
- EXP-005.10A reports 46.8M pixels across 130 scenes; validation matrix sums to 9.36M pixels. These are compatible if matrix scope is validation-only. Add explicit scope labels to future reports.
- Confusion-matrix row totals and derived ratios should be recalculated from the raw matrix in the next diagnostic report. Do not copy rounded percentages as source truth.
- The best epoch was selected using the same 26-scene validation set later reported. Future estimates should distinguish checkpoint-selection validation from an independent final evaluation. Preserve TEST for the final locked evaluation only.
- Dataset grouping by field/plot/date/campaign and adjacency of tiles is not established in the supplied brief. Do not assume random scene splitting is independent.

## 6. Decision register
| Decision | Status |
|---|---|
| Preserve EXP-005.9 checkpoint and reports | Approved |
| Preserve EXP-005.10A reports and error maps | Approved |
| Keep ResNet34 as the controlled baseline | Approved |
| Change class weights immediately | Not approved |
| Change loss immediately | Not approved |
| Increase epochs / resume training immediately | Not approved |
| Replace backbone / introduce SegFormer immediately | Not approved |
| Access TEST during diagnosis or tuning | Prohibited |
| Run read-only EXP-005.11 diagnostics | Proposed next step |
| Authorize new training only after diagnostic gate review | Required |

## 7. Priority order
1. Evaluation integrity and provenance.
2. Dataset split/grouping and scene-level distribution.
3. Mask semantics, omissions and annotation quality.
4. Multispectral integrity: per-band normalization, channel mapping, registration and radiometry.
5. Scene/object-level error analysis and crop-vs-weed risk.
6. Controlled sampling, loss, weighting and augmentation experiments.
7. Training schedule and decoder/resolution studies.
8. Alternative architectures only after the preceding evidence supports them.

## 8. Evidence boundary
This synthesis reflects the experiment values and three audit texts supplied in the conversation. The auditors did not inspect source code, logs, images, raw rasters, model weights or TEST. This repository update is documentary only; it does not independently verify the underlying experiment artifacts or execute any model operation.
