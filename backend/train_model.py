"""
Train and compare ML models (Random Forest, Decision Tree, Logistic Regression)
and save the best model to backend/models/.
"""

import os
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, accuracy_score

BASE_BACKEND = os.path.dirname(__file__)
PROCESSED_DIR = os.path.join(BASE_BACKEND, "processed")
MODELS_DIR = os.path.join(BASE_BACKEND, "models")


def train_models():
    os.makedirs(MODELS_DIR, exist_ok=True)

    X_train = joblib.load(os.path.join(PROCESSED_DIR, "X_train.joblib"))
    X_test = joblib.load(os.path.join(PROCESSED_DIR, "X_test.joblib"))
    y_train = joblib.load(os.path.join(PROCESSED_DIR, "y_train.joblib"))
    y_test = joblib.load(os.path.join(PROCESSED_DIR, "y_test.joblib"))

    models = {
        "random_forest": RandomForestClassifier(n_estimators=150, class_weight="balanced", random_state=42),
        "decision_tree": DecisionTreeClassifier(class_weight="balanced", random_state=42),
        "logistic_regression": LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42),
    }

    results = []
    best_model = None
    best_f1 = -1.0

    for name, model in models.items():
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        f1 = f1_score(y_test, preds)
        acc = accuracy_score(y_test, preds)

        joblib.dump(model, os.path.join(MODELS_DIR, f"{name}.joblib"))
        results.append({"model": name, "accuracy": round(acc, 4), "f1_score": round(f1, 4)})

        if f1 > best_f1:
            best_f1 = f1
            best_model = model

    joblib.dump(best_model, os.path.join(MODELS_DIR, "best_model.joblib"))
    pd.DataFrame(results).to_csv(os.path.join(MODELS_DIR, "model_comparison.csv"), index=False)
    print("Model training complete! Saved to backend/models/")


if __name__ == "__main__":
    train_models()
