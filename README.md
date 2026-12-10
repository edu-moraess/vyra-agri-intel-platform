# VYRA Agri-Intel Platform

Independent research console for the VYRA Agri-Intel perception pipeline.

## Baseline 0.1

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

### Private S3-compatible artifact storage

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

This small validation sample does not establish generalization.
The test split was not accessed and no training was executed during
the platform integration.

## Known limitations

- The frontend still uses same-origin `/api` paths; cross-origin production API configuration is a separate frontend deployment step.
- Authentication, tenant isolation and production authorization are not implemented.
- Geospatial outputs are derived from recorded sidecar metadata; JPEG files do not carry embedded georeferencing.
- Some dashboard modules remain early-stage.
- API schemas and full end-to-end integration tests require further development.
