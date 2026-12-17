# VYRA Agri-Intel Platform

Independent research console for the VYRA Agri-Intel perception pipeline.

## Baseline 0.1

Milestone record: [EXP-001A / B0 — 2026-12-10](docs/research/EXP-001A-B0-MILESTONE-2026-12-10.md).

- Frontend: React, TypeScript and Vite
- Backend: FastAPI
- Data source: native B0 experiment artifacts
- Operating confidence threshold: 0.25
- The platform does not train models or modify checkpoints.

## Architecture

- `frontend/`: browser interface and Vite development server.
- `backend/`: FastAPI endpoints for overview, predictions, validation images and geospatial workspace.
- Perception code and experiment artifacts remain separate from this console.

## Runtime configuration

The backend resolves paths through environment variables in `backend/config.py`.
No application code requires Google Drive to be mounted.

| Variable | Purpose |
| --- | --- |
| `VYRA_DATA_ROOT` | Root directory for local artifacts or the temporary object-storage cache. |
| `VYRA_B0_ARTIFACT_DIR` | Optional explicit B0 artifact directory. |
| `VYRA_EXP001A_DATASET_DIR` | Optional explicit EXP-001A dataset directory. |
| `VYRA_CORS_ORIGINS` | Comma-separated allowed browser origins. |
| `VITE_API_BASE_URL` | Frontend build-time API base URL. Defaults to same-origin `/api`. |

For a separate frontend and backend deployment, set `VITE_API_BASE_URL` to the backend API origin including the `/api` path, for example `https://api.example.com/api`. The backend must allow the frontend origin through `VYRA_CORS_ORIGINS`. This variable is consumed at frontend build time.

## Private S3-compatible artifact storage

When `VYRA_OBJECT_STORAGE_BUCKET` is unset, local/Colab filesystem behavior is unchanged.

When configured, the backend hydrates the minimal runtime set from a private
S3-compatible bucket before serving requests. Tigris settings:

- `VYRA_OBJECT_STORAGE_ENDPOINT_URL=https://t3.storage.dev`
- `VYRA_OBJECT_STORAGE_PREFIX=vyra-agri-intel`
- `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` as runtime secrets
- `VYRA_DATA_ROOT=/tmp/vyra-data` for the ephemeral Render cache

The bucket must contain `<prefix>/storage-manifest.json` using schema
`vyra.object-storage-manifest.v1`. Its `objects` array must enumerate exactly
three B0 JSON artifacts, the EXP-001A geospatial manifest, and the two
validation images. Each entry contains `path`, `sha256`, and `size_bytes`.
Objects are stored at `<prefix>/<path>`.

The backend validates the manifest, rejects unexpected paths, downloads to
temporary staging, verifies size and SHA-256 for every object, and only then
publishes the files into the runtime cache. Missing objects, incomplete
manifests or integrity mismatches prevent startup. Credentials and private
artifacts must never be committed to Git or baked into the Docker image.

This transport manifest does not replace or modify the frozen EXP-001A
dataset manifest or B0 provenance records. The object-storage cache is
ephemeral and is rehydrated on each service start.

For Colab compatibility, when object storage is disabled, the default data
root remains `/content/drive/MyDrive/ArqTechLabs/Agri-Intelligence`.
See `.env.example` for variable names; do not put real credentials there.

## Start backend locally

```bash
pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

## Start frontend locally

```bash
cd frontend
npm ci
npm run dev
```

The Vite development proxy forwards `/api` requests to
`http://127.0.0.1:8000`.

## Run with Docker

```bash
docker build -t vyra-agri-intel-api .
docker run --rm -p 8000:8000 --env-file .env vyra-agri-intel-api
```

The image contains application code only; experiment data is mounted or
provided by the separately configured storage adapter. Do not bake datasets,
checkpoints, credentials or private artifacts into the image.

## API endpoints

- `GET /api/health`
- `GET /api/overview`
- `GET /api/predictions`
- `GET /api/images`
- `GET /api/images/{image_id}`
- `GET /api/geospatial`

## B0 evidence boundary

The current baseline uses two validation images and 247 predictions at
confidence >= 0.25. Independent greedy matching at IoU >= 0.50 reconciled
TP=175, FP=72 and FN=62 against the native B0 metrics.

Reported metrics: precision=0.7085, recall=0.7384, mAP50=0.7054 and
mAP50-95=0.3938. These are results for the current two-image validation
integration/evaluation sample, not evidence of generalization.

The test split was not accessed and no training was executed during
the platform integration. An earlier separate YOLO11n training baseline
performed poorly and must not be conflated with the B0 integration metrics.

## Deployment and validation record (2026-12-10)

PR #5 deploys the backend and frontend as separate Render services:

- Backend: `https://vyra-agri-intel-pr5-homologation.onrender.com`
- Frontend: `https://vyra-agri-intel-pr5-frontend.onrender.com`
- Private artifact storage: Tigris, bucket `vyra-agri-intel-artifacts`

The backend returned successful responses for health, overview, image
listing, predictions and geospatial endpoints. Health reported all integrity
checks passing, including eight geospatial tile records. The image listing
returned the two validation images.

The frontend was opened and visually checked: the Inference Explorer rendered
the validation imagery and detections, and the Geospatial Workspace rendered
the spatial sidecar with EPSG:32632, eight tiles and 247 mapped detections.
The geospatial index attributes 156 detections to validation tile
`24374_250058`, 91 to `18595_247720`, and zero to the other six tiles.
This confirms the deployed UI rendering path; it does not independently
validate the sidecar against the original orthomosaics.

The Render backend environment was confirmed to contain the object-storage
configuration keys and both credential key names. Startup logs emitted the
storage diagnostic and subsequently reported application startup complete.
Because hydration runs synchronously before FastAPI app construction and
startup, successful application startup is strong indirect evidence that the
configured manifest and required object downloads passed the adapter's
validation path. No explicit six-object count was emitted in the logs.
Secret values are not recorded here.

The B0 overview reports run ID `B0_NATIVE_20261208T033259Z`, while individual
prediction records currently use `B0_NATIVE_INFERENCE`. The model digest
matches, but the relationship between experiment run and inference batch IDs
has not yet been explicitly documented or independently reconciled.

## Next research phase: model evolution

The integration milestone is complete enough to shift the primary effort from
deployment checks to model research. Preserve B0 artifacts and metrics as an
immutable comparison baseline.

1. Diagnose B0 errors: false positives/negatives, localization quality,
   object scale and per-image behavior.
2. Form a testable B1 hypothesis using the frozen EXP-001A dataset and the
   observed small-object characteristics.
3. Run controlled experiments with fixed data splits, seeds and evaluation
   protocol; change one meaningful factor at a time.
4. Compare B1 against B0 on the same validation protocol, reporting
   precision, recall, mAP50, mAP50-95 and error breakdowns.
5. Expand agronomic interpretation and multimodal/geospatial-temporal inputs
   only after the detection baseline is better understood.

B0 remains an experimental baseline. No claim of production readiness,
agronomic diagnosis, or generalization is made.

## Known limitations

- Geospatial outputs are derived from recorded sidecar metadata; the original
  source rasters have not yet been independently reopened and compared.
  Coordinate transform, orientation and any resampling behavior still require
  independent verification before production use.
- The relationship between overview/manifest run ID
  `B0_NATIVE_20261208T033259Z` and prediction batch ID
  `B0_NATIVE_INFERENCE` remains to be reconciled from source provenance.
- Authentication, tenant isolation and production authorization are not
  implemented.
- The reported B0 metrics come from two validation images and do not
  establish generalization or production readiness.
- Some dashboard modules remain early-stage.
- API schemas and full end-to-end integration tests require further
  development.


## EXP-005 — Five-band segmentation research (2026-12-17)

The EXP-005.9 training run and EXP-005.10A train/validation diagnostic run are
preserved as immutable research references. Three independent technical
audits (DeepSeek, Manus and Claude) were consolidated into a single decision
record. This update is documentary: it does not train, infer, modify model
artifacts or access TEST.

- [Independent audit synthesis](docs/research/EXP-005/INDEPENDENT-AUDIT-SYNTHESIS.md)
- [EXP-005.9 training record](docs/research/EXP-005/EXP-005.9-TRAINING-RECORD.md)
- [EXP-005.10A diagnostic record](docs/research/EXP-005/EXP-005.10A-DIAGNOSTIC-RECORD.md)
- [EXP-005.11 read-only diagnostic protocol](docs/research/EXP-005/EXP-005.11-DIAGNOSTIC-PROTOCOL.md)
- [Model research roadmap](docs/research/MODEL-RESEARCH-ROADMAP.md)

Current validation FG mIoU is recorded as 46.7917% in EXP-005.9 and
46.7851% in the EXP-005.10A confusion-matrix recomputation. The 0.0066 pp
difference remains a traceability item. The 46.8M pixels across 130 scenes
and 9.36M validation confusion-matrix pixels have compatible scopes
(130 versus 26 scenes at 360,000 pixels each), pending confirmation against
the evaluation implementation.

The next proposed activity is EXP-005.11, a strictly read-only diagnostic
phase covering evaluation integrity, split grouping, masks, five-band
normalization/registration and scene/object-level errors. It is NOT STARTED
and requires operator approval. TEST remains sealed. No new training,
class-weight change, loss change or architecture replacement is authorized
by this documentation.
