"""Optional model loading with an explicit artifact schema and trust boundary."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from config import DATA_DIR
from ml.features import FEATURE_SCHEMA_VERSION, TOTAL_FEATURES

MODEL_DIR = DATA_DIR / "models"


class ModelArtifactError(RuntimeError):
    pass


def load_trusted_model(name: str) -> Any | None:
    """Load a user-trained local model only when opt-in is enabled.

    Joblib uses pickle serialization. Never place untrusted artifacts in this folder.
    """
    if os.getenv("CHESS_ENABLE_MODELS", "0") != "1":
        return None
    if name not in {"opening_classifier", "move_quality"}:
        raise ValueError("Unsupported model name.")
    model_path = MODEL_DIR / f"{name}.joblib"
    manifest_path = MODEL_DIR / f"{name}.json"
    if not model_path.is_file() or not manifest_path.is_file():
        return None
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = {
        "schema_version": FEATURE_SCHEMA_VERSION,
        "feature_count": TOTAL_FEATURES if name == "move_quality" else 783,
        "model_name": name,
    }
    for key, value in expected.items():
        if manifest.get(key) != value:
            raise ModelArtifactError(f"{name} model manifest mismatch: {key}.")
    import sklearn
    if manifest.get("sklearn_version") != sklearn.__version__:
        raise ModelArtifactError("Model scikit-learn version does not match this environment.")
    import joblib
    # Deliberate trust boundary: joblib deserialization can execute code.
    return joblib.load(model_path)
