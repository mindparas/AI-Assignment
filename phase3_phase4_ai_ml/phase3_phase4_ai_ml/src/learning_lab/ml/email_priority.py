"""Train and evaluate a three-class email priority classifier."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline

from learning_lab.config import ROOT_DIR

LABELS = ["High", "Medium", "Low"]


def train_email_priority(data_path: Path | None = None, output_dir: Path | None = None) -> dict[str, Any]:
    data_path = data_path or ROOT_DIR / "data" / "email_priority.csv"
    output_dir = output_dir or ROOT_DIR / "outputs" / "email_priority"
    output_dir.mkdir(parents=True, exist_ok=True)

    if not data_path.exists():
        raise FileNotFoundError(f"Email dataset not found: {data_path}. Run scripts/generate_demo_data.py first.")

    df = pd.read_csv(data_path).fillna("")
    required = {"subject", "body", "priority"}
    if not required.issubset(df.columns):
        raise ValueError(f"Email dataset must contain columns: {sorted(required)}")
    if df["priority"].nunique() < 3:
        raise ValueError("Email dataset must contain all three priority labels: High, Medium and Low.")

    X = (df["subject"].astype(str) + " . " + df["body"].astype(str)).to_numpy()
    y = df["priority"].astype(str).to_numpy()
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    # Word and character TF-IDF capture both meaning-bearing words and short patterns.
    features = FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=25000, sublinear_tf=True)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, max_features=25000, sublinear_tf=True)),
    ])
    model = Pipeline([
        ("features", features),
        ("classifier", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=42)),
    ])
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    macro_f1 = float(f1_score(y_test, predictions, average="macro"))
    weighted_f1 = float(f1_score(y_test, predictions, average="weighted"))
    report = classification_report(y_test, predictions, labels=LABELS, output_dict=True, zero_division=0)
    matrix = confusion_matrix(y_test, predictions, labels=LABELS)

    joblib.dump(model, output_dir / "email_priority_model.joblib")
    (output_dir / "classification_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    pd.DataFrame(matrix, index=LABELS, columns=LABELS).to_csv(output_dir / "confusion_matrix.csv", index_label="actual\\predicted")

    fig, ax = plt.subplots(figsize=(7, 5))
    image = ax.imshow(matrix, cmap="Blues")
    ax.set_title("Email Priority — Confusion Matrix")
    ax.set_xlabel("Predicted label")
    ax.set_ylabel("Actual label")
    ax.set_xticks(range(len(LABELS)), LABELS)
    ax.set_yticks(range(len(LABELS)), LABELS)
    threshold = matrix.max() / 2 if matrix.size else 0
    for row in range(matrix.shape[0]):
        for col in range(matrix.shape[1]):
            ax.text(col, row, str(matrix[row, col]), ha="center", va="center",
                    color="white" if matrix[row, col] > threshold else "black")
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(output_dir / "confusion_matrix.png", dpi=160)
    plt.close(fig)

    metrics = {
        "rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "macro_f1": round(macro_f1, 4),
        "weighted_f1": round(weighted_f1, 4),
        "labels": LABELS,
    }
    (output_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("\nEMAIL PRIORITY RESULTS")
    print(f"Macro F1: {macro_f1:.4f} | Weighted F1: {weighted_f1:.4f}")
    print(f"Confusion matrix: {output_dir / 'confusion_matrix.png'}")
    return metrics


def predict_email(text: str, model_path: Path | None = None) -> str:
    model_path = model_path or ROOT_DIR / "outputs" / "email_priority" / "email_priority_model.joblib"
    if not model_path.exists():
        raise FileNotFoundError("Train the model first with: python -m learning_lab.cli train-email")
    model = joblib.load(model_path)
    return str(model.predict([text])[0])
