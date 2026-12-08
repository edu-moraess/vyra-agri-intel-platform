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
- `backend/`: FastAPI endpoints for overview, predictions and validation images.
- Perception code and experiment artifacts remain separate from this console.

## Runtime requirements

This baseline is configured for Google Colab. The backend reads the B0
payload, report, manifest and validation images from Google Drive paths
configured in `backend/main.py`.

Google Drive must be mounted and the referenced artifacts must exist.
This is a research-runtime configuration, not a portable deployment.

## Start backend

From the platform root:

```bash
pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

## Start frontend

In another session:

```bash
cd frontend
npm ci
npm run dev
```

The Vite development proxy forwards `/api` requests to
`http://127.0.0.1:8000`.

## Production build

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

## B0 evidence boundary

The current baseline uses two validation images and 247 predictions at
confidence >= 0.25. Independent greedy matching at IoU >= 0.50 reconciled
TP=175, FP=72 and FN=62 against the native B0 metrics.

This small validation sample does not establish generalization.
The test split was not accessed and no training was executed during
the platform integration.

## Known limitations

- Backend artifact paths are Colab/Drive-specific.
- No production deployment configuration is included.
- Geospatial outputs are not verified without georeferenced inputs.
- Some dashboard modules remain early-stage.
- API schemas and automated integration tests require further development.
