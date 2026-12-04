"""Customer segmentation with K-Means and silhouette-based K selection."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from learning_lab.config import ROOT_DIR

FEATURES = [
    "age", "annual_income", "spending_score", "visits_per_month",
    "avg_order_value", "months_since_last_purchase", "customer_tenure_months",
]

ACTIONS = {
    "Champions": "Reward loyalty, offer early access, and request referrals.",
    "High-value at risk": "Run a personal win-back campaign and address possible service issues.",
    "High-potential spenders": "Offer relevant premium bundles and increase repeat purchases.",
    "Frequent value seekers": "Use points, bundles, and cross-sell offers to protect visit frequency.",
    "Dormant / low engagement": "Start a reactivation campaign with a targeted incentive.",
    "Occasional customers": "Send educational product recommendations and low-friction offers.",
}


def _name_segments(profile: pd.DataFrame) -> dict[int, str]:
    # Use the cluster-centroid distribution to describe this particular dataset.
    # This avoids hard-coding customer-specific thresholds into K-Means itself.
    high_spend_cutoff = float(profile["spending_score"].quantile(0.75))
    high_visit_cutoff = float(profile["visits_per_month"].quantile(0.75))
    median_spend = float(profile["spending_score"].median())
    median_visits = float(profile["visits_per_month"].median())
    median_recency = float(profile["months_since_last_purchase"].median())

    names: dict[int, str] = {}
    counts: dict[str, int] = {}
    for cluster_id, row in profile.iterrows():
        high_spend = row["spending_score"] >= high_spend_cutoff
        high_visits = row["visits_per_month"] >= high_visit_cutoff
        frequent = row["visits_per_month"] >= median_visits
        recently_active = row["months_since_last_purchase"] <= median_recency
        if high_spend and not recently_active:
            name = "High-value at risk"
        elif high_spend and frequent:
            name = "Champions"
        elif high_visits and row["spending_score"] < high_spend_cutoff:
            name = "Frequent value seekers"
        elif not recently_active and row["visits_per_month"] < median_visits:
            name = "Dormant / low engagement"
        elif row["spending_score"] >= median_spend:
            name = "High-potential spenders"
        else:
            name = "Occasional customers"
        counts[name] = counts.get(name, 0) + 1
        names[int(cluster_id)] = name if counts[name] == 1 else f"{name} ({counts[name]})"
    return names


def segment_customers(data_path: Path | None = None, output_dir: Path | None = None) -> dict[str, Any]:
    data_path = data_path or ROOT_DIR / "data" / "customer_data.csv"
    output_dir = output_dir or ROOT_DIR / "outputs" / "customer_segmentation"
    output_dir.mkdir(parents=True, exist_ok=True)
    if not data_path.exists():
        raise FileNotFoundError(f"Customer dataset not found: {data_path}. Run scripts/generate_demo_data.py first.")

    df = pd.read_csv(data_path)
    missing = [column for column in FEATURES if column not in df.columns]
    if missing:
        raise ValueError(f"Customer dataset is missing required features: {missing}")
    df[FEATURES] = df[FEATURES].apply(pd.to_numeric, errors="coerce")
    df = df.dropna(subset=FEATURES).reset_index(drop=True)
    if len(df) < 10:
        raise ValueError("At least 10 valid customer rows are required for segmentation.")

    scaler = StandardScaler()
    scaled = scaler.fit_transform(df[FEATURES])
    max_k = min(8, len(df) - 1)
    candidate_ks = list(range(2, max_k + 1))
    scores: list[dict[str, float | int]] = []
    models: dict[int, KMeans] = {}
    for k in candidate_ks:
        estimator = KMeans(n_clusters=k, n_init=20, random_state=42)
        cluster_ids = estimator.fit_predict(scaled)
        score = float(silhouette_score(scaled, cluster_ids))
        scores.append({"k": k, "silhouette_score": round(score, 6), "inertia": round(float(estimator.inertia_), 4)})
        models[k] = estimator

    best_k = int(max(scores, key=lambda item: item["silhouette_score"])["k"])
    best_model = models[best_k]
    raw_clusters = best_model.labels_
    df["cluster_id"] = raw_clusters

    profile = df.groupby("cluster_id")[FEATURES].mean().round(2)
    name_map = _name_segments(profile)
    df["segment"] = df["cluster_id"].map(name_map)
    df["business_action"] = df["segment"].map(lambda name: ACTIONS.get(name.split(" (")[0], "Review this segment and test a tailored offer."))

    summary = df.groupby(["cluster_id", "segment"], as_index=False).agg(
        customers=("customer_id", "count") if "customer_id" in df.columns else ("cluster_id", "size"),
        avg_annual_income=("annual_income", "mean"),
        avg_spending_score=("spending_score", "mean"),
        avg_visits_per_month=("visits_per_month", "mean"),
        avg_months_since_last_purchase=("months_since_last_purchase", "mean"),
    )
    summary["business_action"] = summary["segment"].map(lambda name: ACTIONS.get(name.split(" (")[0], "Review this segment and test a tailored offer."))
    summary = summary.round(2)

    df.to_csv(output_dir / "customer_segments.csv", index=False)
    summary.to_csv(output_dir / "segment_business_summary.csv", index=False)
    pd.DataFrame(scores).to_csv(output_dir / "k_selection_metrics.csv", index=False)
    joblib.dump({"model": best_model, "scaler": scaler, "features": FEATURES, "segment_names": name_map}, output_dir / "customer_segmentation_model.joblib")

    # PCA is only used to make a two-dimensional visual; clustering uses all original scaled features.
    coordinates = PCA(n_components=2, random_state=42).fit_transform(scaled)
    fig, ax = plt.subplots(figsize=(8, 6))
    for cluster_id in sorted(df["cluster_id"].unique()):
        mask = df["cluster_id"].to_numpy() == cluster_id
        ax.scatter(coordinates[mask, 0], coordinates[mask, 1], label=name_map[int(cluster_id)], alpha=0.72, s=28)
    ax.set_title(f"Customer Segments (K-Means, selected K={best_k})")
    ax.set_xlabel("PCA component 1")
    ax.set_ylabel("PCA component 2")
    ax.legend(fontsize=8, loc="best")
    fig.tight_layout()
    fig.savefig(output_dir / "customer_segments_pca.png", dpi=160)
    plt.close(fig)

    results = {"customers": int(len(df)), "selected_k": best_k, "silhouette_score": next(x["silhouette_score"] for x in scores if x["k"] == best_k), "segments": summary.to_dict(orient="records")}
    (output_dir / "summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("\nCUSTOMER SEGMENTATION RESULTS")
    print(f"Selected K: {best_k} | Silhouette score: {results['silhouette_score']:.4f}")
    print(summary[["segment", "customers", "business_action"]].to_string(index=False))
    return results
