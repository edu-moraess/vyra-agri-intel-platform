"""Environment-driven runtime configuration for the VYRA API."""

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Mapping


LEGACY_DATA_ROOT = Path(
    "/content/drive/MyDrive/ArqTechLabs/Agri-Intelligence"
)
B0_RELATIVE_PATH = Path(
    "artifacts/exp001b/experiments/B0_20261208T031738Z/B0_VYRA_INTEGRATION"
)
EXP001A_RELATIVE_PATH = Path(
    "artifacts/exp001a/materialized_8_tiles_v2"
)
DEFAULT_CORS_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)


@dataclass(frozen=True)
class RuntimeSettings:
    data_root: Path
    b0_artifact_dir: Path
    exp001a_dataset_dir: Path
    cors_origins: tuple[str, ...]


def load_settings(environ: Mapping[str, str] | None = None) -> RuntimeSettings:
    """Resolve runtime paths and browser origins without mounting a provider."""
    values = os.environ if environ is None else environ

    data_root = Path(
        values.get("VYRA_DATA_ROOT", str(LEGACY_DATA_ROOT))
    ).expanduser()

    b0_artifact_dir = Path(
        values.get(
            "VYRA_B0_ARTIFACT_DIR",
            str(data_root / B0_RELATIVE_PATH),
        )
    ).expanduser()

    exp001a_dataset_dir = Path(
        values.get(
            "VYRA_EXP001A_DATASET_DIR",
            str(data_root / EXP001A_RELATIVE_PATH),
        )
    ).expanduser()

    cors_value = values.get(
        "VYRA_CORS_ORIGINS",
        ",".join(DEFAULT_CORS_ORIGINS),
    )
    cors_origins = tuple(
        origin.strip()
        for origin in cors_value.split(",")
        if origin.strip()
    )

    return RuntimeSettings(
        data_root=data_root,
        b0_artifact_dir=b0_artifact_dir,
        exp001a_dataset_dir=exp001a_dataset_dir,
        cors_origins=cors_origins,
    )
