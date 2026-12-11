"""Optional inference facade; Stockfish remains the authoritative move evaluator."""
from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)


class ModelRegistry:
    def __init__(self) -> None:
        self.opening_model: Any | None = None
        self.quality_model: Any | None = None
        self.enabled = False
        self.error: str | None = None

    def load(self) -> None:
        try:
            from ml.models import load_trusted_model
            self.opening_model = load_trusted_model("opening_classifier")
            self.quality_model = load_trusted_model("move_quality")
            self.enabled = self.opening_model is not None or self.quality_model is not None
            self.error = None
        except Exception as exc:
            self.error = str(exc)
            self.opening_model = None
            self.quality_model = None
            self.enabled = False
            log.exception("Optional ML artifacts were not loaded")

    def predict_opening(self, board) -> dict[str, Any] | None:
        if self.opening_model is None:
            return None
        try:
            from ml.features import position_features
            import pandas as pd
            features = pd.DataFrame([position_features(board)], columns=[f"f{i}" for i in range(783)])
            label = str(self.opening_model.predict(features)[0])
            return {"label": label}
        except Exception as exc:
            log.warning("Opening model inference failed: %s", exc)
            return None

    def predict_quality(self, board, move) -> dict[str, Any] | None:
        if self.quality_model is None:
            return None
        try:
            from ml.features import move_vector
            import pandas as pd
            features = pd.DataFrame([move_vector(board, move)], columns=[f"f{i}" for i in range(926)])
            label = str(self.quality_model.predict(features)[0])
            return {"label": label}
        except Exception as exc:
            log.warning("Move-quality model inference failed: %s", exc)
            return None
