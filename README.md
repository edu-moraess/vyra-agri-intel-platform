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

The backend resolves data paths through environment variables in `backend/config.py`.
No application code requires Google Drive to be mounted.

| Variable | Purpose |
| --- | --- |
| `VYRA_DATA_ROOT` | Root directory containing the experiment artifacts; defaults to the legacy Colab Drive location for backward compatibility. |
| `VYRA_B0_ARTIFACT_DIR` | Optional explicit directory containing the B0 payload, report and run manifest. |
| `VYRA_EXP001A_DATASET_DIR` | Optional explicit directory containing EXP-001A images and geospatial sidecar. |
| `VYRA_CORS_ORIGINS` | Comma-separated list of allowed browser origins. Defaults to local Vite origins. |

When `VYRA_DATA_ROOT` is set, default artifact locations are resolved beneath it:

- `artifacts/exp001b/experiments/B0_20261208T031738Z/B0_VYRA_INTEGRATION`
- `artifacts/exp001a/materialized_8_tiles_v2`

For Colab compatibility, the default data root remains
`/content/drive/MyDrive/ArqTechLabs/Agri-Intelligence`.
This is a compatibility default, not a production requirement. Production
deployments must provide mounted filesystem paths explicitly. Remote object storage is not implemented in this phase.

See `.env.example` for a deployment-oriented example.

## Start backend locally

From the platform root:

```bash
pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

## Start frontend locally

In another session:

```bash
cd frontend
npm ci
npm run dev
```

The Vite development proxy forwards `/api` requests to
`http://127.0.0.1:8000`.

## Run with Docker

Build from the repository root:

```bash
docker build -t vyra-agri-intel-api .
docker run --rm -p 8000:8000 --env-file .env -v /path/to/Agri-Intelligence:/data/Agri-Intelligence vyra-agri-intel-api
```

Set `VYRA_DATA_ROOT=/data/Agri-Intelligence` in the runtime environment.
The image contains application code only; experiment data is mounted or
provided by a separately configured storage adapter. Do not bake datasets,
checkpoints, credentials or private artifacts into the image.

## Production build (frontend)

```bash
cd frontend
npm ci
npm run build
```

Generated files in `frontend/dist/` are not tracked by Git.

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

- Data files are still expected on a filesystem path; remote object storage is a later migration step.
- The frontend still uses same-origin `/api` paths; cross-origin production API configuration is a separate frontend deployment step.
- Authentication, tenant isolation and production authorization are not implemented.
- Geospatial outputs are derived from the recorded sidecar metadata; JPEG files do not carry embedded georeferencing.
- Some dashboard modules remain early-stage.
- API schemas and full end-to-end integration tests require further development.
