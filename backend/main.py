import json
import math
from pathlib import Path

from backend.config import load_settings
from backend.object_storage import hydrate_from_object_storage

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

SETTINGS = load_settings()
STORAGE_BOOTSTRAP = hydrate_from_object_storage(SETTINGS.data_root)

ROOT = SETTINGS.b0_artifact_dir
PAYLOAD = ROOT / "B0_NATIVE_ARTIFACT_PAYLOAD.json"
REPORT = ROOT / "B0_NATIVE_INTEGRATION_REPORT.json"
MANIFEST = ROOT / "B0_NATIVE_RUN_MANIFEST.json"

DATASET_DIR = SETTINGS.exp001a_dataset_dir
IMAGE_DIR = DATASET_DIR / "images" / "val"
GEOSPATIAL_MANIFEST = DATASET_DIR / "GEOSPATIAL_TILE_MANIFEST.json"

app = FastAPI(title="VYRA Agri-Intel API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(SETTINGS.cors_origins),
    allow_methods=["*"],
    allow_headers=["*"],
)

def read_json(path):
    if not path.is_file():
        raise ValueError(f"Arquivo ausente: {path.name}")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Arquivo inválido: {path.name}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"Estrutura inválida em {path.name}: esperado objeto JSON.")
    return value

def load_artifacts():
    payload = read_json(PAYLOAD)
    report = read_json(REPORT)
    manifest = read_json(MANIFEST)

    required_payload = {"run_id", "metrics", "predictions"}
    missing = required_payload - set(payload)
    if missing:
        raise ValueError(f"Payload sem campos obrigatórios: {sorted(missing)}")

    if not isinstance(payload["metrics"], dict):
        raise ValueError("payload.metrics não é um objeto.")
    if not isinstance(payload["predictions"], list):
        raise ValueError("payload.predictions não é uma lista.")
    if not isinstance(report.get("config"), dict):
        raise ValueError("report.config ausente ou inválido.")

    threshold = report["config"].get("confidence_operating_point")
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
        raise ValueError("confidence_operating_point ausente ou não numérico.")
    threshold = float(threshold)
    if not math.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("confidence_operating_point fora do intervalo [0, 1].")

    predictions = payload["predictions"]
    for index, prediction in enumerate(predictions):
        if not isinstance(prediction, dict):
            raise ValueError(f"Predição {index} não é um objeto.")
        score = prediction.get("score")
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            raise ValueError(f"Score inválido na predição {index}.")
        if not math.isfinite(float(score)) or not 0 <= float(score) <= 1:
            raise ValueError(f"Score fora do intervalo [0, 1] na predição {index}.")
        if not isinstance(prediction.get("image_id"), str):
            raise ValueError(f"image_id inválido na predição {index}.")

    return payload, report, manifest, threshold

def integrity_state():
    checks = [
        {"id": "payload", "label": "Payload B0 disponível e legível",
         "ok": PAYLOAD.is_file()},
        {"id": "report", "label": "Relatório B0 disponível e legível",
         "ok": REPORT.is_file()},
        {"id": "manifest", "label": "Manifesto B0 disponível e legível",
         "ok": MANIFEST.is_file()},
        {"id": "validation_images", "label": "Diretório de imagens de validação disponível",
         "ok": IMAGE_DIR.is_dir()},
    ]
    details = []

    # Validate the existing B0 artifacts.
    try:
        load_artifacts()
        checks.extend([
            {"id": "schema", "label": "Estrutura dos artefatos validada", "ok": True},
            {"id": "threshold", "label": "Limiar operacional validado", "ok": True},
            {"id": "predictions", "label": "Predições e scores validados", "ok": True},
        ])
    except Exception as exc:
        checks.extend([
            {"id": "schema", "label": "Estrutura dos artefatos validada", "ok": False},
            {"id": "threshold", "label": "Limiar operacional validado", "ok": False},
            {"id": "predictions", "label": "Predições e scores validados", "ok": False},
        ])
        details.append(f"Artefatos B0: {exc}")

    # Reuse the canonical validator used by /api/geospatial.
    try:
        spatial_manifest, spatial_tiles = load_geospatial_manifest()
        tile_count = len(spatial_tiles)
        checks.extend([
            {
                "id": "geospatial_manifest",
                "label": "Manifesto geoespacial disponível e válido",
                "ok": True,
            },
            {
                "id": "geospatial_tiles",
                "label": "Registros de tiles geoespaciais validados",
                "ok": tile_count > 0,
                "count": tile_count,
            },
        ])
    except Exception as exc:
        checks.extend([
            {
                "id": "geospatial_manifest",
                "label": "Manifesto geoespacial disponível e válido",
                "ok": False,
            },
            {
                "id": "geospatial_tiles",
                "label": "Registros de tiles geoespaciais validados",
                "ok": False,
                "count": 0,
            },
        ])
        details.append(f"Geoespacial: {exc}")

    all_ok = all(item["ok"] for item in checks)
    return {
        "status": "verified" if all_ok else "degraded",
        "checks": checks,
        "detail": "; ".join(details) if details else None,
    }

@app.get("/api/health")
def health():
    integrity = integrity_state()
    return {
        "service_status": "online",
        "operational_status": integrity["status"],
        "service": "VYRA Agri-Intel",
        "integrity": integrity,
    }

@app.get("/api/overview")
def overview():
    try:
        payload, report, manifest, threshold = load_artifacts()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "ARTIFACTS_UNAVAILABLE_OR_INVALID", "message": str(exc)}
        ) from exc

    predictions = payload["predictions"]
    filtered = [p for p in predictions if float(p["score"]) >= threshold]

    per_image = {}
    for prediction in filtered:
        image_id = prediction["image_id"]
        per_image[image_id] = per_image.get(image_id, 0) + 1

    checks = integrity_state()
    return {
        "run_id": payload.get("run_id"),
        "metrics": payload["metrics"],
        "threshold": threshold,
        "prediction_candidates": len(predictions),
        "filtered_prediction_count": len(filtered),
        "per_image_recomputed": per_image,
        "report_status": report.get("status"),
        "test_split_accessed": report.get("test_split_accessed"),
        "training_executed": report.get("training_executed"),
        "manifest": manifest,
        "operational_status": checks["status"],
        "integrity": checks,
    }

@app.get("/api/predictions")
def predictions(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    try:
        payload, report, manifest, threshold = load_artifacts()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "ARTIFACTS_UNAVAILABLE_OR_INVALID", "message": str(exc)}
        ) from exc

    rows = [
        item for item in payload["predictions"]
        if float(item["score"]) >= threshold
    ]
    rows.sort(key=lambda item: float(item["score"]), reverse=True)
    return {
        "total": len(rows),
        "items": rows[offset:offset + limit],
        "threshold": threshold,
    }

@app.get("/api/images")
def list_validation_images():
    if not IMAGE_DIR.is_dir():
        raise HTTPException(
            status_code=503,
            detail={"code": "IMAGE_DIRECTORY_UNAVAILABLE",
                    "message": "Validation image directory is unavailable."}
        )
    items = [
        {"image_id": path.stem, "filename": path.name}
        for path in sorted(IMAGE_DIR.iterdir())
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png"}
    ]
    return {"items": items, "total": len(items)}

@app.get("/api/images/{image_id}")
def get_validation_image(image_id: str):
    if not IMAGE_DIR.is_dir():
        raise HTTPException(status_code=503, detail="Image directory unavailable.")
    matches = [
        path for path in IMAGE_DIR.iterdir()
        if path.is_file()
        and path.stem == image_id
        and path.suffix.lower() in {".jpg", ".jpeg", ".png"}
    ]
    if not matches:
        raise HTTPException(status_code=404, detail="Image not found.")
    return FileResponse(matches[0])


def load_geospatial_manifest():
    """Load the derived EXP-001A sidecar; never infer CRS from JPEG files."""
    value = read_json(GEOSPATIAL_MANIFEST)
    if value.get("schema") != "vyra.geospatial.tile-manifest.v1":
        raise ValueError("Unsupported geospatial manifest schema.")
    if value.get("crs") != "EPSG:32632":
        raise ValueError("Unexpected or missing dataset CRS.")
    tiles = value.get("tiles")
    if not isinstance(tiles, list) or not tiles:
        raise ValueError("Geospatial manifest has no tiles.")
    validated = {}
    for tile in tiles:
        if not isinstance(tile, dict):
            continue
        tile_id = tile.get("tile_id")
        transform = tile.get("tile_affine_transform")
        width, height = tile.get("width_px"), tile.get("height_px")
        if not isinstance(tile_id, str) or not isinstance(transform, list) or len(transform) != 6:
            continue
        if not all(isinstance(v, (int, float)) and math.isfinite(float(v)) for v in transform):
            continue
        if not isinstance(width, int) or not isinstance(height, int) or width <= 0 or height <= 0:
            continue
        if tile.get("crs") != value["crs"]:
            continue
        validated[tile_id] = tile
    if not validated:
        raise ValueError("No valid geospatial tile records.")
    return value, validated


def _pixel_to_map(tile, px, py):
    """Apply GDAL affine coefficients [a,b,c,d,e,f] to tile pixel coordinates."""
    a, b, c, d, e, f = [float(v) for v in tile["tile_affine_transform"]]
    return [a * px + b * py + c, d * px + e * py + f]


@app.get("/api/geospatial")
def geospatial_workspace():
    try:
        spatial_manifest, tiles = load_geospatial_manifest()
        payload, report, run_manifest, threshold = load_artifacts()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "GEOSPATIAL_DATA_UNAVAILABLE", "message": str(exc)}
        ) from exc

    # Match only detections whose image_id exactly matches a manifest tile.
    grouped = {tile_id: [] for tile_id in tiles}
    for prediction in payload["predictions"]:
        if float(prediction["score"]) < threshold:
            continue
        image_id = prediction.get("image_id")
        if image_id not in grouped:
            continue
        bbox = prediction.get("bbox_xyxy")
        if not isinstance(bbox, list) or len(bbox) != 4:
            continue
        try:
            x1, y1, x2, y2 = [float(v) for v in bbox]
        except (TypeError, ValueError):
            continue
        tile = tiles[image_id]
        width, height = tile["width_px"], tile["height_px"]
        if not all(math.isfinite(v) for v in (x1, y1, x2, y2)):
            continue
        if x2 <= x1 or y2 <= y1 or x1 < 0 or y1 < 0 or x2 > width or y2 > height:
            continue
        center_x, center_y = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        map_x, map_y = _pixel_to_map(tile, center_x, center_y)
        grouped[image_id].append({
            "prediction_id": prediction.get("prediction_id"),
            "score": float(prediction["score"]),
            "bbox_xyxy_px": [x1, y1, x2, y2],
            "pixel_center": [center_x, center_y],
            "coordinates": [map_x, map_y],
        })

    output_tiles = []
    features = []
    for tile_id, tile in tiles.items():
        a, b, c, d, e, f = [float(v) for v in tile["tile_affine_transform"]]
        w, h = tile["width_px"], tile["height_px"]
        corners = [
            _pixel_to_map(tile, 0, 0),
            _pixel_to_map(tile, w, 0),
            _pixel_to_map(tile, w, h),
            _pixel_to_map(tile, 0, h),
            _pixel_to_map(tile, 0, 0),
        ]
        detections = grouped[tile_id]
        output_tiles.append({
            "tile_id": tile_id,
            "split": tile.get("split"),
            "source_id": tile.get("source_id"),
            "image_path": tile.get("image_path"),
            "crs": tile.get("crs"),
            "width_px": w,
            "height_px": h,
            "bounds_xy": tile.get("bounds_xy"),
            "transform_status": tile.get("status"),
            "detection_count": len(detections),
            "detections": detections,
            "footprint": corners,
        })
        for detection in detections:
            features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": detection["coordinates"]},
                "properties": {
                    "tile_id": tile_id,
                    "split": tile.get("split"),
                    "source_id": tile.get("source_id"),
                    "prediction_id": detection["prediction_id"],
                    "score": detection["score"],
                    "bbox_xyxy_px": detection["bbox_xyxy_px"],
                },
            })

    return {
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": spatial_manifest["crs"]}},
        "schema": spatial_manifest["schema"],
        "experiment": spatial_manifest.get("experiment"),
        "dataset_version": spatial_manifest.get("dataset_version"),
        "source_manifest_sha256": spatial_manifest.get("source_manifest_sha256"),
        "coordinate_units": spatial_manifest.get("coordinate_units"),
        "pixel_size_nominal_m": spatial_manifest.get("pixel_size_nominal_m"),
        "provenance_status": "DERIVED_FROM_RECORDED_SOURCE_METADATA_NOT_REOPENED_IN_THIS_SESSION",
        "threshold": threshold,
        "tiles": output_tiles,
        "features": features,
        "feature_count": len(features),
        "limitations": spatial_manifest.get("limitations", []),
    }


# Serve the compiled React application from the same origin as the API.
FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend_dist"
FRONTEND_INDEX = FRONTEND_DIST / "index.html"

if not FRONTEND_INDEX.is_file():
    raise RuntimeError(f"Frontend build not found: {FRONTEND_INDEX}")

app.mount(
    "/assets",
    StaticFiles(directory=FRONTEND_DIST / "assets"),
    name="frontend-assets",
)


@app.get("/", include_in_schema=False)
def frontend_home():
    return FileResponse(FRONTEND_INDEX)
