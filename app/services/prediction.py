from numbers import Real
from typing import Any

import joblib
import numpy as np
import pandas as pd
from fastapi import HTTPException

from config import MODEL_PATH
from schemas import SensorReading

# Map API field -> training column name if they differ.
# Adjust the right-hand side to match what your model was trained on.
# key = name as stored in the model's `features` (from X_train.columns)
# value = attribute name on SensorReading / key in `row`
FEATURE_MAP = {
    "Soil Moisture": "soil_moisture",
    "Temperature":   "temperature",
    "Air Humidity":      "humidity",
}

_bundle: dict[str, Any] | None = None


def load_model() -> dict[str, Any]:
    global _bundle

    if _bundle is not None:
        return _bundle
    if not MODEL_PATH.is_file():
        raise HTTPException(
            status_code=503,
            detail=(
                "The trained model is not configured. Set "
                "IRRIGATION_MODEL_PATH to a scikit-learn-compatible .joblib model."
            ),
        )

    loaded = joblib.load(MODEL_PATH)

    if isinstance(loaded, dict):
        bundle = {
            "model":    loaded.get("model"),
            "features": loaded.get("features"),
            "classes":  loaded.get("classes"),
        }
    else:
        bundle = {"model": loaded, "features": None, "classes": None}

    if not callable(getattr(bundle["model"], "predict", None)):
        raise RuntimeError("The configured model must provide a predict() method.")

    _bundle = bundle
    return _bundle


def model_is_configured() -> bool:
    return MODEL_PATH.is_file() or _bundle is not None


def predict_watering_state(reading: SensorReading, bundle: dict[str, Any]) -> int:
    model = bundle["model"]
    features = bundle.get("features")

    row = {
        "soil_moisture": reading.soil_moisture,
        "temperature":   reading.temperature,
        "humidity":      reading.humidity,
    }

    if features:
        try:
            data = {f: [row[FEATURE_MAP.get(f, f)]] for f in features}
        except KeyError as error:
            raise ValueError(
                f"Missing feature required by the model: {error.args[0]!r}"
            ) from error
        X = pd.DataFrame(data)          # columns == training names, correct order
    else:
        X = pd.DataFrame([row])         # fallback, same as before but with names

    result = model.predict(X)

    try:
        prediction = result[0]
    except (IndexError, KeyError, TypeError) as error:
        raise ValueError("The model must return one prediction for one reading.") from error

    if not isinstance(prediction, Real) or prediction not in (0, 1):
        raise ValueError("The model prediction must be either 0 or 1.")
    return int(prediction)