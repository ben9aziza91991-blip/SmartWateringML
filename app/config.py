import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = Path(
    os.getenv("IRRIGATION_MODEL_PATH", str(BASE_DIR / "model" / "irrigation_model.joblib"))
)
