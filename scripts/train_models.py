"""Train optional models with game-grouped holdout evaluation."""
from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from sklearn.model_selection import GroupShuffleSplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config import DATA_DIR
from ml.features import FEATURE_SCHEMA_VERSION, TOTAL_FEATURES


def split_by_game(frame: pd.DataFrame, target: str):
    required = {"game_id", target}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {', '.join(sorted(missing))}.")
    if frame.empty or frame[["game_id", target]].isna().any().any():
        raise ValueError("Dataset must contain non-empty game IDs and labels without missing values.")
    if frame["game_id"].nunique() < 4:
        raise ValueError("At least four distinct PGN games are required for a meaningful grouped holdout.")
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    train_idx, test_idx = next(splitter.split(frame, frame[target], groups=frame["game_id"]))
    train, test = frame.iloc[train_idx], frame.iloc[test_idx]
    if train[target].nunique() < 2:
        raise ValueError("Training partition contains fewer than two classes; add more varied games.")
    if test.empty:
        raise ValueError("Test partition is empty.")
    return train, test


def train_opening() -> dict:
    path = DATA_DIR / "processed" / "opening_positions.csv"
    frame = pd.read_csv(path)
    feature_cols = [f"f{i}" for i in range(783)]
    if not set(feature_cols).issubset(frame.columns):
        raise ValueError("Opening feature schema mismatch: expected 783 numbered features.")
    train, test = split_by_game(frame, "label")
    model = RandomForestClassifier(n_estimators=350, min_samples_leaf=2, class_weight="balanced_subsample", n_jobs=-1, random_state=42)
    model.fit(train[feature_cols], train["label"])
    predictions = model.predict(test[feature_cols])
    report = classification_report(test["label"], predictions, output_dict=True, zero_division=0)
    evaluation_labels = sorted(set(train["label"].astype(str)) | set(test["label"].astype(str)))
    result = {"accuracy": accuracy_score(test["label"], predictions), "report": report,
              "confusion_matrix": confusion_matrix(test["label"], predictions, labels=evaluation_labels).tolist(),
              "confusion_matrix_labels": evaluation_labels, "classes": model.classes_.tolist(),
              "unseen_test_classes": sorted(set(test["label"].astype(str)) - set(model.classes_.astype(str))),
              "test_rows": len(test), "train_games": train.game_id.nunique(), "test_games": test.game_id.nunique()}
    _save("opening_classifier", model, feature_count=783, metrics=result)
    return result


def train_move_quality() -> dict:
    path = DATA_DIR / "processed" / "move_quality.csv"
    frame = pd.read_csv(path)
    feature_cols = [f"f{i}" for i in range(TOTAL_FEATURES)]
    if not set(feature_cols).issubset(frame.columns):
        raise ValueError(f"Move-quality feature schema mismatch: expected {TOTAL_FEATURES} numbered features.")
    train, test = split_by_game(frame, "label")
    model = HistGradientBoostingClassifier(max_iter=180, learning_rate=0.08, l2_regularization=1.0, random_state=42)
    class_counts = train["label"].value_counts()
    sample_weights = train["label"].map({label: len(train) / (len(class_counts) * count) for label, count in class_counts.items()})
    model.fit(train[feature_cols], train["label"], sample_weight=sample_weights)
    predictions = model.predict(test[feature_cols])
    report = classification_report(test["label"], predictions, output_dict=True, zero_division=0)
    evaluation_labels = sorted(set(train["label"].astype(str)) | set(test["label"].astype(str)))
    result = {"accuracy": accuracy_score(test["label"], predictions), "report": report,
              "confusion_matrix": confusion_matrix(test["label"], predictions, labels=evaluation_labels).tolist(),
              "confusion_matrix_labels": evaluation_labels, "classes": model.classes_.tolist(),
              "unseen_test_classes": sorted(set(test["label"].astype(str)) - set(model.classes_.astype(str))),
              "test_rows": len(test), "train_games": train.game_id.nunique(), "test_games": test.game_id.nunique()}
    _save("move_quality", model, feature_count=TOTAL_FEATURES, metrics=result)
    return result


def _save(name: str, model, *, feature_count: int, metrics: dict) -> None:
    target = DATA_DIR / "models"
    target.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, target / f"{name}.joblib")
    manifest = {"model_name": name, "schema_version": FEATURE_SCHEMA_VERSION, "feature_count": feature_count,
                "sklearn_version": sklearn.__version__, "created_at": datetime.now(timezone.utc).isoformat(),
                "metrics": metrics}
    (target / f"{name}.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    results = {}
    try:
        results["opening_classifier"] = train_opening()
        results["move_quality"] = train_move_quality()
    except (FileNotFoundError, ValueError, KeyError, pd.errors.EmptyDataError) as exc:
        logging.error("Training stopped safely: %s", exc)
        return 2
    (DATA_DIR / "reports").mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "reports" / "training_metrics.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
