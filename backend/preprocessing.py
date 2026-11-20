"""
Dataset preprocessing for AI4I 2020 Predictive Maintenance Dataset.
Place ai4i2020.csv inside datasets/ before running this script.
"""

import os
import joblib
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_PATH = os.path.join(BASE_DIR, "datasets", "ai4i2020.csv")
PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "processed")


def run_preprocessing():
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"Dataset not found at {DATA_PATH}. Please add ai4i2020.csv.")

    os.makedirs(PROCESSED_DIR, exist_ok=True)
    df = pd.read_csv(DATA_PATH)

    feature_cols = [
        "Type",
        "Air temperature [K]",
        "Process temperature [K]",
        "Rotational speed [rpm]",
        "Torque [Nm]",
        "Tool wear [min]",
    ]
    target_col = "Machine failure"

    X = df[feature_cols]
    y = df[target_col]

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), ["Type"]),
            ("num", StandardScaler(), feature_cols[1:]),
        ]
    )

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    X_train_proc = preprocessor.fit_transform(X_train)
    X_test_proc = preprocessor.transform(X_test)

    joblib.dump(preprocessor, os.path.join(PROCESSED_DIR, "preprocessor.joblib"))
    joblib.dump(X_train_proc, os.path.join(PROCESSED_DIR, "X_train.joblib"))
    joblib.dump(X_test_proc, os.path.join(PROCESSED_DIR, "X_test.joblib"))
    joblib.dump(y_train, os.path.join(PROCESSED_DIR, "y_train.joblib"))
    joblib.dump(y_test, os.path.join(PROCESSED_DIR, "y_test.joblib"))
    print("Preprocessing complete! Files saved in backend/processed/")


if __name__ == "__main__":
    run_preprocessing()
