
from pathlib import Path
import json
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

PAYLOAD = Path(r'/content/drive/MyDrive/ArqTechLabs/Agri-Intelligence/artifacts/exp001b/experiments/B0_20261208T031738Z/B0_VYRA_INTEGRATION/B0_NATIVE_ARTIFACT_PAYLOAD.json')
REPORT = Path(r'/content/drive/MyDrive/ArqTechLabs/Agri-Intelligence/artifacts/exp001b/experiments/B0_20261208T031738Z/B0_VYRA_INTEGRATION/B0_NATIVE_INTEGRATION_REPORT.json')
MANIFEST = Path(r'/content/drive/MyDrive/ArqTechLabs/Agri-Intelligence/artifacts/exp001b/experiments/B0_20261208T031738Z/B0_VYRA_INTEGRATION/B0_NATIVE_RUN_MANIFEST.json')

app = FastAPI(title="VYRA Agri-Intel API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

def read_json(path):
    return json.loads(path.read_text())

@app.get("/api/health")
def health():
    return {"status": "online", "service": "VYRA Agri-Intel"}

@app.get("/api/overview")
def overview():
    payload = read_json(PAYLOAD)
    report = read_json(REPORT)
    manifest = read_json(MANIFEST)

    threshold = float(report.get("config", {}).get(
        "confidence_operating_point", 0.25
    ))
    predictions = payload.get("predictions", [])
    filtered = [
        p for p in predictions
        if float(p.get("score", 0)) >= threshold
    ]

    per_image = {}
    for p in filtered:
        image_id = p.get("image_id", "unknown")
        per_image[image_id] = per_image.get(image_id, 0) + 1

    return {
        "run_id": payload.get("run_id"),
        "metrics": payload.get("metrics", {}),
        "threshold": threshold,
        "prediction_candidates": len(predictions),
        "filtered_prediction_count": len(filtered),
        "per_image_recomputed": per_image,
        "report_status": report.get("status"),
        "test_split_accessed": report.get("test_split_accessed"),
        "training_executed": report.get("training_executed"),
        "manifest": manifest,
    }

@app.get("/api/predictions")
def predictions(limit: int = 100, offset: int = 0):
    payload = read_json(PAYLOAD)
    report = read_json(REPORT)
    threshold = float(report.get("config", {}).get(
        "confidence_operating_point", 0.25
    ))
    rows = [
        p for p in payload.get("predictions", [])
        if float(p.get("score", 0)) >= threshold
    ]
    rows.sort(key=lambda x: float(x.get("score", 0)), reverse=True)
    return {
        "total": len(rows),
        "items": rows[max(0, offset):max(0, offset)+min(limit, 500)]
    }


from fastapi.responses import FileResponse

IMAGE_DIR = Path(r'/content/drive/MyDrive/ArqTechLabs/Agri-Intelligence/artifacts/exp001a/materialized_8_tiles_v2/images/val')

@app.get("/api/images")
def list_validation_images():
    return {
        "items": [
            {"image_id": p.stem, "filename": p.name}
            for p in sorted(IMAGE_DIR.iterdir())
            if p.suffix.lower() in [".jpg", ".jpeg", ".png"]
        ]
    }

@app.get("/api/images/{image_id}")
def get_validation_image(image_id: str):
    matches = [
        p for p in IMAGE_DIR.iterdir()
        if p.stem == image_id
        and p.suffix.lower() in [".jpg", ".jpeg", ".png"]
    ]
    if not matches:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(matches[0])
