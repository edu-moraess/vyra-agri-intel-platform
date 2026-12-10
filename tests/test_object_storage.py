import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.object_storage import (
    MANIFEST_SCHEMA,
    REQUIRED_OBJECTS,
    hydrate_from_object_storage,
)


class Body:
    def __init__(self, value):
        self.value = value

    def read(self):
        return self.value


class FakeS3:
    def __init__(self, objects):
        self.objects = objects

    def get_object(self, Bucket, Key):
        return {"Body": Body(self.objects[Key])}


class ObjectStorageTests(unittest.TestCase):
    def test_disabled_without_bucket(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(
                hydrate_from_object_storage(Path(root), {}),
                {"enabled": False, "downloaded": 0},
            )

    def test_downloads_and_verifies_exact_artifact_set(self):
        prefix = "vyra-agri-intel"
        contents = {path: path.encode() for path in REQUIRED_OBJECTS}
        entries = [
            {"path": path, "sha256": hashlib.sha256(data).hexdigest(),
             "size_bytes": len(data)}
            for path, data in contents.items()
        ]
        objects = {
            f"{prefix}/storage-manifest.json": json.dumps(
                {"schema": MANIFEST_SCHEMA, "objects": entries}
            ).encode(),
            **{f"{prefix}/{path}": data for path, data in contents.items()},
        }
        env = {
            "VYRA_OBJECT_STORAGE_BUCKET": "private-bucket",
            "AWS_ACCESS_KEY_ID": "tid_test",
            "AWS_SECRET_ACCESS_KEY": "tsec_test",
        }
        with tempfile.TemporaryDirectory() as root:
            with patch("boto3.client", return_value=FakeS3(objects)):
                result = hydrate_from_object_storage(Path(root), env)
            self.assertEqual(result["downloaded"], len(REQUIRED_OBJECTS))
            self.assertEqual(result["integrity"], "sha256_verified")
            for path, data in contents.items():
                self.assertEqual((Path(root) / path).read_bytes(), data)

    def test_rejects_incomplete_manifest(self):
        env = {
            "VYRA_OBJECT_STORAGE_BUCKET": "private-bucket",
            "AWS_ACCESS_KEY_ID": "tid_test",
            "AWS_SECRET_ACCESS_KEY": "tsec_test",
        }
        objects = {
            "vyra-agri-intel/storage-manifest.json": json.dumps(
                {"schema": MANIFEST_SCHEMA, "objects": []}
            ).encode()
        }
        with tempfile.TemporaryDirectory() as root:
            with patch("boto3.client", return_value=FakeS3(objects)):
                with self.assertRaisesRegex(RuntimeError, "Object set mismatch"):
                    hydrate_from_object_storage(Path(root), env)


if __name__ == "__main__":
    unittest.main()
