"""Pin approved artifact bytes before any joblib/pickle deserialization.

The baseline is versioned with reviewed source. If both the source baseline
and artifacts can be modified by an attacker, this check is not sufficient.
"""
from hashlib import sha256
from hmac import compare_digest
from io import BytesIO
from pathlib import Path
from types import MappingProxyType


class ArtifactIntegrityError(RuntimeError):
    """The selected artifact does not match the reviewed baseline."""


# GitHub main 4421982b1d8e72fb0b9113179288fe75e91c5336:
# model/preprocessor Git blob SHAs matched the contributor's supplied files.
APPROVED_ARTIFACTS = MappingProxyType({
    "random_forest_sensor_model.pkl": (
        11847545, "e12a9cf2bbc62114061f24d158aee00f41601fb6e0f8ec3f8ed81de3d13ee9b3"
    ),
    "random_forest_model.pkl": (
        9612089, "fe5ac24702d7bae3a8977d618e02e18a4391643181e522b493b3f43eb1039460"
    ),
    "preprocessor.pkl": (
        3249, "a87d8dcdd86c0af4abaa6b63c8bd6321a69f44889a931232fbd627a010ec53d5"
    ),
})


def verified_artifact(path: Path) -> BytesIO:
    """Read bounded bytes, validate SHA-256 and return the same verified bytes."""
    path = Path(path)
    expected = APPROVED_ARTIFACTS.get(path.name)
    if expected is None:
        raise ArtifactIntegrityError("Artifact is not in the approved baseline")
    size, digest = expected
    with path.open("rb") as stream:
        data = stream.read(size + 1)
    if len(data) != size or not compare_digest(sha256(data).hexdigest(), digest):
        raise ArtifactIntegrityError(f"Artifact integrity check failed: {path.name}")
    return BytesIO(data)


def load_approved_pair(model_path: Path, preprocessor_path: Path, loader):
    """Check BOTH artifacts before calling the (potentially executing) loader."""
    if (Path(model_path).name, Path(preprocessor_path).name) != (
        "random_forest_model.pkl", "preprocessor.pkl"
    ):
        raise ArtifactIntegrityError("Unexpected model or preprocessor name")
    with verified_artifact(model_path) as model, verified_artifact(preprocessor_path) as preprocessor:
        return loader(model), loader(preprocessor)
