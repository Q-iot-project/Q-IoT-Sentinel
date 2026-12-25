"""Verify the actual approved Random Forest/preprocessor without unpickling."""
import ast
import hashlib
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from backend.app.ai.artifact_integrity import (
    APPROVED_ARTIFACTS, ArtifactIntegrityError, load_approved_pair, verified_artifact
)

MODELS = Path(__file__).resolve().parents[2] / "backend/app/ai/models"


class TestModelIntegrity(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.model = Path(folder.name) / "random_forest_model.pkl"
        self.preprocessor = Path(folder.name) / "preprocessor.pkl"
        for path in (self.model, self.preprocessor):
            shutil.copyfile(MODELS / path.name, path)

    def test_approved_pair_matches_baseline(self):
        seen = []
        def loader(data):
            seen.append(hashlib.sha256(data.read()).hexdigest())
            return "verified"
        self.assertEqual(load_approved_pair(self.model, self.preprocessor, loader),
                         ("verified", "verified"))
        self.assertEqual(seen, [APPROVED_ARTIFACTS[p.name][1] for p in
                               (self.model, self.preprocessor)])

    @staticmethod
    def flip_one_byte(path):
        with path.open("r+b") as stream:
            value = stream.read(1)
            stream.seek(0)
            stream.write(bytes([value[0] ^ 1]))

    def test_modified_model_rejected_before_loader(self):
        self.flip_one_byte(self.model)
        loader = Mock()
        with self.assertRaises(ArtifactIntegrityError):
            load_approved_pair(self.model, self.preprocessor, loader)
        loader.assert_not_called()

    def test_modified_preprocessor_rejected_before_either_loader(self):
        self.flip_one_byte(self.preprocessor)
        loader = Mock()
        with self.assertRaises(ArtifactIntegrityError):
            load_approved_pair(self.model, self.preprocessor, loader)
        loader.assert_not_called()

    def test_truncated_artifact_rejected(self):
        self.preprocessor.write_bytes(b"truncated")
        with self.assertRaises(ArtifactIntegrityError):
            verified_artifact(self.preprocessor)

    def test_extra_bytes_rejected(self):
        with self.preprocessor.open("ab") as stream:
            stream.write(b"extra")
        with self.assertRaises(ArtifactIntegrityError):
            verified_artifact(self.preprocessor)

    def test_unknown_artifact_rejected(self):
        unknown = self.model.with_name("other.pkl")
        unknown.write_bytes(b"synthetic")
        with self.assertRaises(ArtifactIntegrityError):
            verified_artifact(unknown)

    def test_swapped_artifact_roles_rejected(self):
        loader = Mock()
        with self.assertRaises(ArtifactIntegrityError):
            load_approved_pair(self.preprocessor, self.model, loader)
        loader.assert_not_called()

    def test_predictor_uses_verified_loader(self):
        path = MODELS.parent / "predictor.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        self.assertTrue(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                            and n.func.id == "load_approved_pair" for n in ast.walk(tree)))
