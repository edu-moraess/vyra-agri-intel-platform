"""Hydrate the minimal frozen VYRA artifact set from private S3-compatible storage."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path, PurePosixPath
from typing import Mapping

B0_FILES = (
    "artifacts/exp001b/experiments/B0_20261208T031738Z/B0_VYRA_INTEGRATION/B0_NATIVE_ARTIFACT_PAYLOAD.json",
    "artifacts/exp001b/experiments/B0_20261208T031738Z/B0_VYRA_INTEGRATION/B0_NATIVE_INTEGRATION_REPORT.json",
    "artifacts/exp001b/experiments/B0_20261208T031738Z/B0_VYRA_INTEGRATION/B0_NATIVE_RUN_MANIFEST.json",
)
EXP001A_FILES = (
    "artifacts/exp001a/materialized_8_tiles_v2/GEOSPATIAL_TILE_MANIFEST.json",
    "artifacts/exp001a/materialized_8_tiles_v2/images/val/18595_247720.jpg",
    "artifacts/exp001a/materialized_8_tiles_v2/images/val/24374_250058.jpg",
)
REQUIRED_OBJECTS = frozenset(B0_FILES + EXP001A_FILES)
MANIFEST_SCHEMA = "vyra.object-storage-manifest.v1"


def _safe_relative_key(value: object) -> str:
    if not isinstance(value, str) or not value or "\\" in value:
        raise ValueError("Invalid object key in storage manifest.")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise ValueError("Unsafe object key in storage manifest.")
    normalized = path.as_posix()
    if normalized not in REQUIRED_OBJECTS:
        raise ValueError(f"Unexpected object in storage manifest: {normalized}")
    return normalized


def hydrate_from_object_storage(
    data_root: Path,
    environ: Mapping[str, str] | None = None,
) -> dict:
    """Download and SHA-256 verify the exact frozen runtime set.

    When VYRA_OBJECT_STORAGE_BUCKET is unset, local/Colab behavior is unchanged.
    """
    values = os.environ if environ is None else environ
    bucket = values.get("VYRA_OBJECT_STORAGE_BUCKET", "").strip()
    if not bucket:
        return {"enabled": False, "downloaded": 0}

    endpoint = values.get("VYRA_OBJECT_STORAGE_ENDPOINT_URL", "https://t3.storage.dev").strip()
    access_key = values.get("AWS_ACCESS_KEY_ID", "").strip()
    secret_key = values.get("AWS_SECRET_ACCESS_KEY", "").strip()
    prefix = values.get("VYRA_OBJECT_STORAGE_PREFIX", "vyra-agri-intel").strip("/")
    if not endpoint or not access_key or not secret_key:
        raise RuntimeError(
            "Object storage is enabled but endpoint/access credentials are incomplete."
        )

    try:
        import boto3
        from botocore.config import Config
    except ImportError as exc:
        raise RuntimeError("boto3 is required when object storage is enabled.") from exc

    # Emit credential-shape metadata only; never log credential values or fingerprints.
    print(
        "[VYRA_OBJECT_STORAGE_DIAGNOSTIC] "
        f"access_key_present={bool(access_key)} "
        f"access_key_prefix_tid={access_key.startswith('tid_')} "
        f"access_key_length={len(access_key)} "
        f"secret_key_present={bool(secret_key)} "
        f"secret_key_prefix_tsec={secret_key.startswith('tsec_')} "
        f"access_key_had_outer_whitespace={values.get('AWS_ACCESS_KEY_ID', '') != access_key} "
        f"secret_key_had_outer_whitespace={values.get('AWS_SECRET_ACCESS_KEY', '') != secret_key} "
        f"endpoint={endpoint} region=auto addressing_style=virtual",
        flush=True,
    )

    client = boto3.client(
        "s3",
        endpoint_url=endpoint,
        region_name="auto",
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}),
    )
    manifest_key = "/".join(part for part in (prefix, "storage-manifest.json") if part)
    response = client.get_object(Bucket=bucket, Key=manifest_key)
    manifest = json.loads(response["Body"].read().decode("utf-8"))
    if not isinstance(manifest, dict) or manifest.get("schema") != MANIFEST_SCHEMA:
        raise RuntimeError("Unsupported object-storage manifest schema.")

    entries = manifest.get("objects")
    if not isinstance(entries, list):
        raise RuntimeError("Object-storage manifest has no objects list.")

    expected = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise RuntimeError("Invalid object entry in storage manifest.")
        relative = _safe_relative_key(entry.get("path"))
        digest = entry.get("sha256")
        size = entry.get("size_bytes")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise RuntimeError(f"Invalid SHA-256 for {relative}.")
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise RuntimeError(f"Invalid size for {relative}.")
        if relative in expected:
            raise RuntimeError(f"Duplicate object in storage manifest: {relative}.")
        expected[relative] = (digest, size)

    if set(expected) != REQUIRED_OBJECTS:
        missing = sorted(REQUIRED_OBJECTS - set(expected))
        extra = sorted(set(expected) - REQUIRED_OBJECTS)
        raise RuntimeError(
            f"Object set mismatch; missing={missing}; unexpected={extra}"
        )

    data_root = Path(data_root)
    data_root.mkdir(parents=True, exist_ok=True)
    downloaded = 0
    with tempfile.TemporaryDirectory(prefix="vyra-artifacts-") as temp_dir:
        staging = Path(temp_dir)
        staged = []
        for relative, (expected_hash, expected_size) in expected.items():
            object_key = "/".join(part for part in (prefix, relative) if part)
            body = client.get_object(Bucket=bucket, Key=object_key)["Body"]
            content = body.read()
            actual_hash = hashlib.sha256(content).hexdigest()
            if len(content) != expected_size or actual_hash != expected_hash:
                raise RuntimeError(f"Integrity verification failed for {relative}.")
            target = staging / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            staged.append((target, data_root / relative))

        # Publish only after every object has passed size and SHA-256 validation.
        for source, destination in staged:
            destination.parent.mkdir(parents=True, exist_ok=True)
            os.replace(source, destination)
            downloaded += 1

    return {
        "enabled": True,
        "bucket": bucket,
        "downloaded": downloaded,
        "manifest_key": manifest_key,
        "integrity": "sha256_verified",
    }
