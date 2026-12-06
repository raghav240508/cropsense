"""ML inference service wrapping cropRF.pkl and OOD unusual-combination detection."""

from __future__ import annotations

import json
import warnings
from pathlib import Path
from typing import Any

import joblib
import numpy as np

warnings.filterwarnings("ignore", category=UserWarning)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = PROJECT_ROOT / "ml" / "model" / "cropRF.pkl"
OOD_PATH = PROJECT_ROOT / "ml" / "model" / "ood_detector.pkl"
META_PATH = PROJECT_ROOT / "ml" / "model" / "model_metadata.json"

FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
LOW_CONFIDENCE_THRESHOLD = 0.60

# Option B practical agronomic input caps paired with dataset range warnings
INPUT_CAPS: dict[str, tuple[float, float]] = {
    "N": (0.0, 250.0),
    "P": (0.0, 250.0),
    "K": (0.0, 300.0),
    "ph": (0.0, 14.0),
    "temperature": (0.0, 60.0),
    "humidity": (0.0, 100.0),
    "rainfall": (0.0, 500.0),
}


class CropModelService:
    """Loads cropRF.pkl + OOD detector and executes top-3 predictions with unusual-input flagging."""

    def __init__(
        self,
        model_path: Path = MODEL_PATH,
        meta_path: Path = META_PATH,
        ood_path: Path = OOD_PATH,
    ) -> None:
        self.model_path = model_path
        self.meta_path = meta_path
        self.ood_path = ood_path
        self._model = None
        self._metadata: dict[str, Any] | None = None
        self._ood: dict[str, Any] | None = None

    def load(self) -> tuple[Any, dict[str, Any]]:
        """Lazily load and cache the trained Random Forest model, OOD artifact, and metadata."""
        if self._model is None:
            if not self.model_path.exists():
                raise FileNotFoundError(
                    f"Trained model not found at {self.model_path}. Run ml/train_model.py first."
                )
            self._model = joblib.load(self.model_path)

        if self._metadata is None:
            if self.meta_path.exists():
                self._metadata = json.loads(self.meta_path.read_text(encoding="utf-8"))
            else:
                self._metadata = {
                    "classes": [str(c) for c in self._model.classes_],
                    "classes_count": len(self._model.classes_),
                    "features": FEATURES,
                    "feature_ranges": {},
                }

        if self._ood is None and self.ood_path.exists():
            try:
                self._ood = joblib.load(self.ood_path)
            except Exception:
                self._ood = None

        return self._model, self._metadata

    def get_metadata(self) -> dict[str, Any]:
        """Return model metadata dictionary including Option B input caps."""
        _, metadata = self.load()
        out = dict(metadata)
        out["input_caps"] = {k: list(v) for k, v in INPUT_CAPS.items()}
        return out

    def check_feature_ranges(self, sample: dict[str, float]) -> tuple[list[str], list[dict[str, Any]]]:
        """Compare input measurements against the dataset's min/max training bounds."""
        _, metadata = self.load()
        ranges = metadata.get("feature_ranges", {})
        warnings_list: list[str] = []
        out_of_range: list[dict[str, Any]] = []

        for feat in FEATURES:
            bounds = ranges.get(feat)
            if not bounds:
                continue
            lo = float(bounds["min"])
            hi = float(bounds["max"])
            val = float(sample[feat])
            if val < lo or val > hi:
                direction = "below" if val < lo else "above"
                warnings_list.append(
                    f"{feat}={val:.2f} is {direction} trained range ({lo:.2f} to {hi:.2f})"
                )
                out_of_range.append({"feature": feat, "value": val, "range": [lo, hi]})

        return warnings_list, out_of_range

    def check_unusual_combination(self, sample: dict[str, float]) -> dict[str, Any]:
        """Detect combinations that are multivariate outliers relative to training crop clusters."""
        _, metadata = self.load()
        vec = np.array([float(sample[f]) for f in FEATURES], dtype=float)

        if self._ood:
            scaler = self._ood["scaler"]
            iso = self._ood["iso_forest"]
            iso_thresh = float(self._ood["iso_threshold"])
            dist_thresh = float(self._ood["dist_threshold"])
            means = self._ood["class_means"]
            stds = self._ood["class_stds"]
            classes = self._ood["classes"]

            x_scaled = scaler.transform(vec.reshape(1, -1))
            iso_score = float(iso.decision_function(x_scaled)[0])
            diffs = (vec[None, :] - means) / stds  # (22, 7)
            rms_dists = np.sqrt(np.mean(diffs ** 2, axis=1))
            best_idx = int(np.argmin(rms_dists))
            nearest_crop = str(classes[best_idx])
            nearest_dist = float(rms_dists[best_idx])
            per_feat_z = np.abs(diffs[best_idx])
            deviating = [
                {
                    "feature": FEATURES[i],
                    "z_score": round(float(per_feat_z[i]), 2),
                    "crop_mean": round(float(means[best_idx, i]), 2),
                    "value": round(float(vec[i]), 2),
                }
                for i in np.argsort(per_feat_z)[::-1][:3]
                if per_feat_z[i] >= 2.2
            ]
            iso_flag = iso_score < iso_thresh
            dist_flag = nearest_dist > dist_thresh
            return {
                "is_unusual_combination": bool(iso_flag or dist_flag),
                "iso_flag": bool(iso_flag),
                "dist_flag": bool(dist_flag),
                "iso_score": round(iso_score, 4),
                "iso_threshold": round(iso_thresh, 4),
                "nearest_crop": nearest_crop,
                "nearest_distance": round(nearest_dist, 3),
                "dist_threshold": round(dist_thresh, 3),
                "deviating_features": deviating,
            }

        # Fallback using saved feature std & ideal centroids if ood_detector.pkl absent
        ranges = metadata.get("feature_ranges", {})
        stds = np.array([max(1e-3, float((ranges.get(f) or {}).get("std", 10.0))) for f in FEATURES])
        profiles = metadata.get("crop_ideal_profiles", {})
        nearest_crop = "rice"
        nearest_dist = 0.0
        if profiles:
            best_d = 1e9
            for crop_name, prof in profiles.items():
                mu = np.array([float(prof.get(f, 0.0)) for f in FEATURES])
                d = float(np.sqrt(np.mean(((vec - mu) / stds) ** 2)))
                if d < best_d:
                    best_d = d
                    nearest_crop = crop_name
            nearest_dist = best_d
        dist_flag = nearest_dist > 2.8
        return {
            "is_unusual_combination": bool(dist_flag),
            "iso_flag": False,
            "dist_flag": bool(dist_flag),
            "iso_score": None,
            "iso_threshold": None,
            "nearest_crop": nearest_crop,
            "nearest_distance": round(nearest_dist, 3),
            "dist_threshold": 2.8,
            "deviating_features": [],
        }

    def predict(self, sample: dict[str, float]) -> dict[str, Any]:
        """Run Random Forest inference and flag out-of-range or unusual combinations."""
        model, metadata = self.load()
        ordered_row = {feat: float(sample[feat]) for feat in FEATURES}
        input_arr = np.array([[ordered_row[feat] for feat in FEATURES]], dtype=float)

        proba = model.predict_proba(input_arr)[0]
        ranked_indices = np.argsort(proba)[::-1]
        classes = [str(c) for c in model.classes_]

        top_idx = int(ranked_indices[0])
        top_crop = classes[top_idx]
        top_conf = round(float(proba[top_idx]), 4)

        alternatives = [
            {
                "crop": classes[int(idx)],
                "confidence": round(float(proba[int(idx)]), 4),
            }
            for idx in ranked_indices[1:3]
        ]

        top_3 = [
            {
                "rank": rank + 1,
                "crop": classes[int(idx)],
                "confidence": round(float(proba[int(idx)]), 4),
                "confidence_percent": round(float(proba[int(idx)]) * 100, 1),
            }
            for rank, idx in enumerate(ranked_indices[:3])
        ]

        warnings_list, out_of_range = self.check_feature_ranges(ordered_row)
        unusual_info = self.check_unusual_combination(ordered_row)
        is_unusual = bool(out_of_range or unusual_info["is_unusual_combination"])

        if out_of_range:
            status = "OUT_OF_RANGE"
        elif unusual_info["is_unusual_combination"]:
            status = "UNUSUAL_COMBINATION"
        elif top_conf < LOW_CONFIDENCE_THRESHOLD:
            status = "LOW_CONFIDENCE"
            warnings_list.append(
                "Prediction confidence is below 60%. Please verify soil measurements."
            )
        else:
            status = "OK"

        if unusual_info["is_unusual_combination"]:
            dev_names = ", ".join(d["feature"] for d in unusual_info.get("deviating_features", []))
            extra = f" (closest match: {unusual_info['nearest_crop']}, distance {unusual_info['nearest_distance']:.2f} > {unusual_info['dist_threshold']:.2f})"
            detail_part = f" — conflicting values: {dev_names}" if dev_names else ""
            warnings_list.append(
                f"Unusual soil/weather combination relative to training data{extra}{detail_part}. Treat prediction as exploratory reference only."
            )

        if is_unusual:
            conf_level = "UNUSUAL"
        elif top_conf >= 0.80:
            conf_level = "HIGH"
        elif top_conf >= 0.60:
            conf_level = "MODERATE"
        else:
            conf_level = "LOW"

        return {
            "crop": top_crop,
            "confidence": top_conf,
            "confidence_percent": round(top_conf * 100, 1),
            "confidence_level": conf_level,
            "is_unusual": is_unusual,
            "unusual_info": unusual_info,
            "top_3": top_3,
            "alternatives": alternatives,
            "warnings": warnings_list,
            "out_of_range": out_of_range,
            "status": status,
            "model": f"RandomForestClassifier ({metadata.get('best_params', {})})",
        }
