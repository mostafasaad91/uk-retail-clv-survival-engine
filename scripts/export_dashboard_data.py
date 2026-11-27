"""
Export compact, verified JSON payload for the Live 4-Page Interactive Web Dashboard
(docs/dashboard_data.json) directly from pipeline outputs.
"""

from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "outputs"
DOCS_DIR = ROOT / "docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)


def main():
    metrics = json.loads((OUT_DIR / "metrics.json").read_text(encoding="utf-8"))

    monthly = pd.read_csv(OUT_DIR / "star_schema" / "v_monthly_executive_kpis.csv")
    forecast = pd.read_csv(OUT_DIR / "weekly_revenue_forecast.csv")
    vip = pd.read_csv(OUT_DIR / "clv_vip_predictions_top500.csv")
    anomalies = pd.read_csv(OUT_DIR / "anomaly_watchlist.csv")
    bundles = pd.read_csv(OUT_DIR / "sku_recommendations.csv")
    cohort = pd.read_csv(OUT_DIR / "cohort_retention_matrix.csv")

    # Compact weekly forecast (last 36 weeks of history + 12w holdout + 8w forward)
    fc_tail = forecast.tail(56).copy()
    fc_records = []
    for _, r in fc_tail.iterrows():
        fc_records.append({
            "week": str(r["order_week"]),
            "date": str(r["week_start_date"]),
            "actual": None if pd.isna(r["actual_rev_gbp"]) else round(float(r["actual_rev_gbp"]), 2),
            "forecast": None if pd.isna(r["forecast_rev_gbp"]) else round(float(r["forecast_rev_gbp"]), 2),
            "lower": None if pd.isna(r["lower_80_gbp"]) else round(float(r["lower_80_gbp"]), 2),
            "upper": None if pd.isna(r["upper_80_gbp"]) else round(float(r["upper_80_gbp"]), 2),
            "type": str(r["period_type"]),
        })

    # Monthly series
    monthly_records = []
    for _, r in monthly.iterrows():
        monthly_records.append({
            "month": str(r["order_month"]),
            "revenue": round(float(r["revenue_gbp"]), 2),
            "invoices": int(r["invoices"]),
            "customers": int(r["active_customers"]),
            "aov": round(float(r["avg_order_value_gbp"]), 2),
        })

    # Top 250 VIPs for fast client-side search & sort
    vip_records = []
    for _, r in vip.head(250).iterrows():
        is_uk_val = int(r.get("is_uk", 1)) if pd.notna(r.get("is_uk", 1)) else 1
        vip_records.append({
            "id": str(int(r["customer_id"])) if pd.notna(r["customer_id"]) else "",
            "country": "United Kingdom" if is_uk_val == 1 else "International",
            "freq": int(r.get("frequency_orders", 0)),
            "recency": int(round(float(r.get("recency_days", 0)))),
            "hist_rev": round(float(r.get("monetary_gbp", 0)), 2),
            "buy_prob": round(float(r["pred_buy_prob"]), 4),
            "pred_clv": round(float(r["pred_clv_90d_gbp"]), 2),
            "actual_90d": round(float(r["future_90d_spend"]), 2),
            "decile": int(r["clv_decile"]),
            "tier": str(r.get("crm_tier", "VIP")),
        })

    # All 118 Isolation Forest anomalies
    anom_records = []
    for _, r in anomalies.iterrows():
        anom_records.append({
            "id": str(int(r["customer_id"])) if pd.notna(r["customer_id"]) else "",
            "country": str(r.get("country", "United Kingdom")),
            "invoices": int(r.get("orders", 0)),
            "gross_rev": round(float(r.get("revenue_gbp", 0)), 2),
            "canceled_inv": int(r.get("canceled_invoices", 0)),
            "canceled_val": round(float(r.get("canceled_gbp", 0)), 2),
            "cancel_ratio_pct": round(float(r.get("cancel_rate_pct", 0)), 1),
            "score": round(float(r.get("anomaly_score", 0)), 4),
            "pc1": round(float(r.get("pca_1", 0)), 2),
            "pc2": round(float(r.get("pca_2", 0)), 2),
            "archetype": str(r.get("anomaly_reason", "Outlier")),
        })

    # Top 200 high-lift market basket bundles
    bundle_records = []
    for _, r in bundles.head(200).iterrows():
        bundle_records.append({
            "sku_a": str(r["sku_a"]),
            "prod_a": str(r["product_a"]),
            "sku_b": str(r["sku_b"]),
            "prod_b": str(r["product_b"]),
            "co_orders": int(r["co_orders"]),
            "support_pct": round(float(r["support_pct"]), 2),
            "conf_pct": round(float(r["confidence_pct"]), 1),
            "lift": round(float(r["lift"]), 2),
            "svd_cos": round(float(r["svd_cosine_pct"]), 1),
        })

    # Cohort retention first 12 cohorts x months 0..12
    cohort_rows = []
    month_cols = [c for c in cohort.columns if c.isdigit() and int(c) <= 12]
    for _, r in cohort.head(14).iterrows():
        vals = [None if pd.isna(r[c]) else round(float(r[c]), 1) for c in month_cols]
        cohort_rows.append({
            "cohort": str(r["cohort_month"]),
            "size": int(r["cohort_size"]) if "cohort_size" in cohort.columns and pd.notna(r["cohort_size"]) else None,
            "months": vals,
        })

    payload = {
        "qa": metrics["qa_audit"],
        "clv": {
            "snapshots": metrics["clv_engine"]["snapshots"],
            "selected_classifier": metrics["clv_engine"]["selected_classifier"],
            "selected_regressor": metrics["clv_engine"]["selected_regressor"],
            "classifiers": metrics["clv_engine"]["stage_a_classification"],
            "regressors": metrics["clv_engine"]["stage_b_clv_regression"],
            "deciles": metrics["clv_engine"]["clv_deciles"],
            "top20_capture_pct": metrics["clv_engine"]["top20pct_predicted_actual_rev_capture_pct"],
            "shap": metrics["clv_engine"]["top_shap_features"],
            "roi": metrics["clv_engine"]["retention_roi_optimization"],
            "slices": metrics["clv_engine"]["slice_error_audit"],
        },
        "survival": metrics["survival_and_cohorts"],
        "anomalies_summary": metrics["anomaly_detection"],
        "basket_summary": {
            "invoices_mined": metrics["market_basket_svd"]["invoices_mined"],
            "top_skus_embedded": metrics["market_basket_svd"]["top_skus_embedded"],
            "svd_variance_pct": metrics["market_basket_svd"]["svd_variance_explained_pct"],
            "bundles_found": metrics["market_basket_svd"]["high_lift_bundles_found"],
            "max_lift": metrics["market_basket_svd"]["max_bundle_lift"],
        },
        "forecast_summary": metrics["weekly_forecast"],
        "abc_pareto": metrics["abc_pareto"],
        "top5_countries": metrics["top5_countries"],
        "monthly": monthly_records,
        "weekly_forecast": fc_records,
        "vip_table": vip_records,
        "anomaly_table": anom_records,
        "bundle_table": bundle_records,
        "cohorts": cohort_rows,
    }

    out_path = DOCS_DIR / "dashboard_data.json"
    out_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
