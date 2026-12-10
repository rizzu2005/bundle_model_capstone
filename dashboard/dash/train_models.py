"""Train daily loss models from the Dummy_Harian sheet export.

Profit models are selected and supplied separately as model_hari1-3.joblib.
"""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error
from sklearn.model_selection import train_test_split

from model_siklus import LOSS_FEATURE_COLS


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "dataset_dummy_harian.csv"
MODEL_DIR = ROOT / "models"
LOSS_MODEL_FILE = "loss_harian.joblib"
LOSS_TARGETS = {"susut": "susut_kg", "mati": "mati_kg"}


def _rmse(actual, predicted):
    return float(np.sqrt(mean_squared_error(actual, predicted)))


def train():
    df = pd.read_csv(DATA_PATH)
    required = {
        *LOSS_FEATURE_COLS, *LOSS_TARGETS.values(), "is_dummy",
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Dataset Dummy_Harian tidak memiliki kolom: {', '.join(sorted(missing))}")
    df = df.loc[df["is_dummy"].astype(int) == 1].copy()
    if len(df) < 50:
        raise ValueError("Dataset Dummy_Harian terlalu kecil untuk melatih model.")
    if df[list(required - {"is_dummy"})].isna().any().any():
        raise ValueError("Dataset Dummy_Harian berisi nilai kosong pada fitur atau target model.")
    MODEL_DIR.mkdir(exist_ok=True)

    features = df[LOSS_FEATURE_COLS].astype(float)
    indices = np.arange(len(df))
    train_idx, test_idx = train_test_split(indices, test_size=0.2, random_state=42)
    loss_models = {}
    for key, target_name in LOSS_TARGETS.items():
        target = df[target_name].astype(float)
        model = RandomForestRegressor(
            n_estimators=300, min_samples_leaf=2, random_state=42, n_jobs=-1,
        )
        model.fit(features.iloc[train_idx], target.iloc[train_idx])
        loss_rmse = _rmse(target.iloc[test_idx], model.predict(features.iloc[test_idx]))
        model.fit(features, target)
        loss_models[key] = {
            "model": model,
            "nama": f"Random Forest {target_name} (Dummy_Harian)",
            "rmse_test": loss_rmse,
            "batas": [max(0.0, float(target.min())), float(target.max())],
        }

    bundle = {
        "kolom": list(features.columns),
        "loss_models": loss_models,
        "sumber_data": "Dummy_Harian",
        "jumlah_data_latih": len(df),
    }
    joblib.dump(bundle, MODEL_DIR / LOSS_MODEL_FILE, compress=3)
    print(
        f"Dummy_Harian ({len(df)} baris): "
        + ", ".join(f"{key} RMSE={item['rmse_test']:.3f}" for key, item in loss_models.items())
    )


if __name__ == "__main__":
    train()
