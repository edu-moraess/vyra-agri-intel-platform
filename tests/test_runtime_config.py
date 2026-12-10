import unittest
from pathlib import Path

from backend.config import (
    DEFAULT_CORS_ORIGINS,
    LEGACY_DATA_ROOT,
    load_settings,
)


class RuntimeSettingsTests(unittest.TestCase):
    def test_defaults_preserve_colab_compatibility(self):
        settings = load_settings({})
        self.assertEqual(settings.data_root, LEGACY_DATA_ROOT)
        self.assertEqual(
            settings.b0_artifact_dir,
            LEGACY_DATA_ROOT
            / "artifacts/exp001b/experiments/B0_20261208T031738Z/B0_VYRA_INTEGRATION",
        )
        self.assertEqual(
            settings.exp001a_dataset_dir,
            LEGACY_DATA_ROOT / "artifacts/exp001a/materialized_8_tiles_v2",
        )
        self.assertEqual(settings.cors_origins, DEFAULT_CORS_ORIGINS)

    def test_data_root_relocates_default_artifact_directories(self):
        settings = load_settings({"VYRA_DATA_ROOT": "/srv/vyra-data"})
        self.assertEqual(settings.data_root, Path("/srv/vyra-data"))
        self.assertEqual(
            settings.b0_artifact_dir,
            Path("/srv/vyra-data")
            / "artifacts/exp001b/experiments/B0_20261208T031738Z/B0_VYRA_INTEGRATION",
        )
        self.assertEqual(
            settings.exp001a_dataset_dir,
            Path("/srv/vyra-data") / "artifacts/exp001a/materialized_8_tiles_v2",
        )

    def test_explicit_paths_override_data_root_defaults(self):
        settings = load_settings({
            "VYRA_DATA_ROOT": "/srv/vyra-data",
            "VYRA_B0_ARTIFACT_DIR": "/mnt/b0",
            "VYRA_EXP001A_DATASET_DIR": "/mnt/exp001a",
        })
        self.assertEqual(settings.b0_artifact_dir, Path("/mnt/b0"))
        self.assertEqual(settings.exp001a_dataset_dir, Path("/mnt/exp001a"))

    def test_cors_origins_are_parsed_and_empty_values_ignored(self):
        settings = load_settings({
            "VYRA_CORS_ORIGINS": "https://app.example.com, http://localhost:5173,",
        })
        self.assertEqual(
            settings.cors_origins,
            ("https://app.example.com", "http://localhost:5173"),
        )


if __name__ == "__main__":
    unittest.main()
