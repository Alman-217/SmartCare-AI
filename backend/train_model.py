"""
Trains two models on the synthetic hospital dataset:

1. A RandomForestRegressor that predicts next-hour queue size for a
   resource given its current state.
2. A RandomForestClassifier that predicts the probability a resource
   is heading toward a bottleneck.

Both are saved to backend/models/ with joblib so main.py can load them
without retraining on every request.
"""

import json
import os

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, mean_absolute_error, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder

from simulator import RESOURCES, generate_dataset

FEATURES = [
    "resource",
    "hour",
    "capacity",
    "arrivals",
    "emergency_cases",
    "current_queue",
    "service_minutes",
    "throughput_per_hour",
]

MODEL_DIR = os.path.join(os.path.dirname(__file__), "models")


def build_features(df: pd.DataFrame, encoder: OneHotEncoder = None):
    resource_dummies = pd.get_dummies(df["resource"], prefix="resource")
    for r in RESOURCES:
        col = f"resource_{r}"
        if col not in resource_dummies:
            resource_dummies[col] = 0
    numeric = df[[c for c in FEATURES if c != "resource"]]
    X = pd.concat([numeric.reset_index(drop=True), resource_dummies.reset_index(drop=True)], axis=1)
    return X


def main():
    os.makedirs(MODEL_DIR, exist_ok=True)

    print("Generating synthetic training data...")
    df = generate_dataset(n_scenarios=800, hours_per_scenario=24, seed=42)

    X = build_features(df)
    y_queue = df["next_queue"]
    y_bottleneck = df["bottleneck"]

    X_train, X_test, yq_train, yq_test, yb_train, yb_test = train_test_split(
        X, y_queue, y_bottleneck, test_size=0.2, random_state=42
    )

    print("Training queue regressor...")
    regressor = RandomForestRegressor(n_estimators=200, max_depth=12, random_state=42, n_jobs=-1)
    regressor.fit(X_train, yq_train)
    mae = mean_absolute_error(yq_test, regressor.predict(X_test))
    print(f"  Queue regressor MAE: {mae:.2f} patients")

    print("Training bottleneck classifier...")
    classifier = RandomForestClassifier(
        n_estimators=200, max_depth=10, random_state=42, n_jobs=-1, class_weight="balanced"
    )
    classifier.fit(X_train, yb_train)
    preds = classifier.predict(X_test)
    probs = classifier.predict_proba(X_test)[:, 1]
    acc = accuracy_score(yb_test, preds)
    try:
        auc = roc_auc_score(yb_test, probs)
    except ValueError:
        auc = float("nan")
    print(f"  Bottleneck classifier accuracy: {acc:.3f}, ROC-AUC: {auc:.3f}")

    joblib.dump(regressor, os.path.join(MODEL_DIR, "queue_regressor.joblib"))
    joblib.dump(classifier, os.path.join(MODEL_DIR, "bottleneck_classifier.joblib"))
    joblib.dump(list(X.columns), os.path.join(MODEL_DIR, "feature_columns.joblib"))

    metrics = {"queue_mae": mae, "bottleneck_accuracy": acc, "bottleneck_auc": None if np.isnan(auc) else auc}
    with open(os.path.join(MODEL_DIR, "metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)

    print(f"Saved models to {MODEL_DIR}")


if __name__ == "__main__":
    main()