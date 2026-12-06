"""Train and export the CropSense Random Forest model, OOD detector, and ML benchmarks."""

from __future__ import annotations

import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "ml" / "data" / "Crop(1).csv"
MODEL_DIR = PROJECT_ROOT / "ml" / "model"
MODEL_PATH = MODEL_DIR / "cropRF.pkl"
OOD_PATH = MODEL_DIR / "ood_detector.pkl"
META_PATH = MODEL_DIR / "model_metadata.json"

FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]


def _build_ood_artifact(X_train: pd.DataFrame, y_train: pd.Series) -> dict:
    """Fit StandardScaler + IsolationForest + per-crop standardized cluster statistics."""
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_train[FEATURES].values)

    iso_forest = IsolationForest(
        n_estimators=200,
        contamination=0.02,
        random_state=42,
    )
    iso_forest.fit(X_scaled)
    train_iso_scores = iso_forest.decision_function(X_scaled)
    iso_threshold = float(np.percentile(train_iso_scores, 1.5))

    class_stats: dict[str, dict[str, list[float]]] = {}
    classes_ordered = sorted(str(c) for c in y_train.unique())
    y_str = y_train.astype(str).values
    means_mat = []
    stds_mat = []

    for crop in classes_ordered:
        mask = y_str == crop
        grp = X_train.iloc[mask][FEATURES].values
        mu = grp.mean(axis=0)
        # Floor per-class std at 25% of global feature std to avoid dividing by near-zero
        sd = np.maximum(grp.std(axis=0), scaler.scale_ * 0.25)
        class_stats[crop] = {
            "mean": [round(float(v), 4) for v in mu],
            "std": [round(float(v), 4) for v in sd],
        }
        means_mat.append(mu)
        stds_mat.append(sd)

    means_arr = np.array(means_mat)  # (22, 7)
    stds_arr = np.array(stds_mat)    # (22, 7)

    # Compute RMS z-distance to nearest crop centroid for every training row
    diffs = (X_train[FEATURES].values[:, None, :] - means_arr[None, :, :]) / stds_arr[None, :, :]
    rms_dists = np.sqrt(np.mean(diffs ** 2, axis=2))  # (N, 22)
    min_train_dists = rms_dists.min(axis=1)
    dist_threshold = float(np.percentile(min_train_dists, 99.5))

    return {
        "features": FEATURES,
        "scaler": scaler,
        "iso_forest": iso_forest,
        "iso_threshold": round(iso_threshold, 6),
        "classes": classes_ordered,
        "class_means": means_arr,
        "class_stds": stds_arr,
        "class_stats": class_stats,
        "dist_threshold": round(dist_threshold, 4),
    }


def _evaluate_classifiers(
    X_train: pd.DataFrame,
    X_test: pd.DataFrame,
    y_train: pd.Series,
    y_test: pd.Series,
    best_rf: RandomForestClassifier,
    rf_cv_score: float,
    rf_fit_ms: int,
) -> list[dict]:
    """Compare Random Forest against multiple ML baselines on identical split & CV."""
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    rf_preds = best_rf.predict(X_test)
    results = [
        {
            "name": "Random Forest (Tuned)",
            "cv_accuracy": round(float(rf_cv_score), 6),
            "test_accuracy": round(float(accuracy_score(y_test, rf_preds)), 6),
            "macro_f1": round(float(f1_score(y_test, rf_preds, average="macro")), 6),
            "fit_ms": rf_fit_ms,
        }
    ]

    candidates = [
        ("Decision Tree", DecisionTreeClassifier(random_state=42)),
        ("Gradient Boosting", GradientBoostingClassifier(n_estimators=80, random_state=42)),
        ("SVM (RBF Kernel)", make_pipeline(StandardScaler(), SVC(kernel="rbf", C=10.0, random_state=42))),
        ("K-Nearest Neighbors (k=5)", make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5))),
        ("Logistic Regression", make_pipeline(StandardScaler(), LogisticRegression(max_iter=1500, random_state=42))),
    ]

    for name, est in candidates:
        t0 = time.perf_counter()
        cv_scores = cross_val_score(est, X_train, y_train, cv=cv, scoring="accuracy")
        est.fit(X_train, y_train)
        preds = est.predict(X_test)
        fit_ms = int(round((time.perf_counter() - t0) * 1000))
        results.append(
            {
                "name": name,
                "cv_accuracy": round(float(cv_scores.mean()), 6),
                "test_accuracy": round(float(accuracy_score(y_test, preds)), 6),
                "macro_f1": round(float(f1_score(y_test, preds, average="macro")), 6),
                "fit_ms": fit_ms,
            }
        )

    results.sort(key=lambda r: (r["test_accuracy"], r["cv_accuracy"]), reverse=True)
    return results


def _measure_stability(
    best_rf: RandomForestClassifier,
    X_test: pd.DataFrame,
    ranges: dict[str, dict[str, float]],
) -> dict:
    """Measure Top-1 stability & Top-3 overlap under controlled +/-5% and +/-10% feature perturbations."""
    rng = np.random.default_rng(42)
    base_proba = best_rf.predict_proba(X_test)
    classes = best_rf.classes_
    base_top1 = classes[np.argmax(base_proba, axis=1)]
    base_top3_idx = np.argsort(base_proba, axis=1)[:, -3:]

    def _run_noise(pct: float) -> dict[str, float]:
        top1_matches = []
        top3_matches = []
        for _ in range(5):
            X_noisy = X_test.copy()
            for col in FEATURES:
                span = max(1e-6, ranges[col]["max"] - ranges[col]["min"])
                noise = rng.normal(0.0, pct * span, size=len(X_test))
                X_noisy[col] = np.clip(X_noisy[col].values + noise, 0.0, None)
            p_noisy = best_rf.predict_proba(X_noisy)
            pred_top1 = classes[np.argmax(p_noisy, axis=1)]
            top1_matches.append(float(np.mean(pred_top1 == base_top1)))
            matches_3 = [
                base_top1[i] in classes[np.argsort(p_noisy[i])[-3:]]
                for i in range(len(X_test))
            ]
            top3_matches.append(float(np.mean(matches_3)))
        return {
            "top1_stability": round(float(np.mean(top1_matches)), 4),
            "top3_retention": round(float(np.mean(top3_matches)), 4),
        }

    per_feature = {}
    for col in FEATURES:
        X_one = X_test.copy()
        span = max(1e-6, ranges[col]["max"] - ranges[col]["min"])
        X_one[col] = np.clip(X_one[col].values + 0.05 * span, 0.0, None)
        pred_one = best_rf.predict(X_one)
        per_feature[col] = round(float(np.mean(pred_one == base_top1)), 4)

    _ = base_top3_idx
    return {
        "perturbation_5pct": _run_noise(0.05),
        "perturbation_10pct": _run_noise(0.10),
        "single_feature_5pct_shift_stability": per_feature,
    }


def train_and_save() -> dict:
    """Train Random Forest + OOD unusual-combination detector and export full metadata."""
    df = pd.read_csv(DATA_PATH)
    df["label"] = df["label"].astype(str)

    X = df[FEATURES]
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    param_grid = {
        "n_estimators": [100, 200, 300],
        "max_depth": [None, 10, 20],
        "min_samples_split": [2, 5],
    }

    t0 = time.perf_counter()
    grid = GridSearchCV(
        RandomForestClassifier(random_state=42, n_jobs=-1),
        param_grid,
        cv=5,
        scoring="accuracy",
        n_jobs=-1,
    )
    grid.fit(X_train, y_train)
    rf_fit_ms = int(round((time.perf_counter() - t0) * 1000))

    best_rf = grid.best_estimator_
    test_preds = best_rf.predict(X_test)
    test_acc = float(accuracy_score(y_test, test_preds))

    ood_artifact = _build_ood_artifact(X_train, y_train)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_rf, MODEL_PATH)
    joblib.dump(ood_artifact, OOD_PATH)

    feature_ranges = {
        col: {
            "min": float(df[col].min()),
            "max": float(df[col].max()),
            "mean": float(df[col].mean()),
            "std": float(df[col].std()),
        }
        for col in FEATURES
    }

    importances = {
        col: round(float(imp), 6)
        for col, imp in zip(FEATURES, best_rf.feature_importances_)
    }

    crop_profiles = {}
    for crop_name, grp in df.groupby("label"):
        crop_profiles[crop_name] = {
            col: round(float(grp[col].mean()), 2) for col in FEATURES
        }

    report = classification_report(y_test, test_preds, output_dict=True, zero_division=0)
    class_wise_metrics = {
        str(c): {
            "precision": round(float(report[str(c)]["precision"]), 4),
            "recall": round(float(report[str(c)]["recall"]), 4),
            "f1_score": round(float(report[str(c)]["f1-score"]), 4),
            "support": int(report[str(c)]["support"]),
        }
        for c in best_rf.classes_
        if str(c) in report
    }

    comparison = _evaluate_classifiers(
        X_train, X_test, y_train, y_test, best_rf, float(grid.best_score_), rf_fit_ms
    )
    stability = _measure_stability(best_rf, X_test, feature_ranges)

    metadata = {
        "model_type": "RandomForestClassifier",
        "dataset_rows": int(len(df)),
        "dataset_columns": int(df.shape[1]),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "classes": [str(c) for c in best_rf.classes_],
        "classes_count": int(len(best_rf.classes_)),
        "features": FEATURES,
        "best_params": grid.best_params_,
        "best_cv_score": round(float(grid.best_score_), 6),
        "test_accuracy": round(test_acc, 6),
        "feature_ranges": feature_ranges,
        "feature_importances": importances,
        "crop_ideal_profiles": crop_profiles,
        "classifier_comparison": comparison,
        "class_wise_metrics": class_wise_metrics,
        "stability_analysis": stability,
        "ood_detector": {
            "method": "IsolationForest + Nearest-Crop Z-Distance",
            "dist_threshold": ood_artifact["dist_threshold"],
            "iso_threshold": ood_artifact["iso_threshold"],
        },
    }

    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print(f"Best params: {grid.best_params_}")
    print(f"Best CV score: {grid.best_score_:.6f}")
    print(f"Test accuracy: {test_acc:.6f}")
    print(f"OOD dist_threshold={ood_artifact['dist_threshold']} iso_threshold={ood_artifact['iso_threshold']}")
    print(f"Saved model to: {MODEL_PATH}")
    print(f"Saved OOD detector to: {OOD_PATH}")
    print(f"Saved metadata to: {META_PATH}")
    return metadata


if __name__ == "__main__":
    train_and_save()
