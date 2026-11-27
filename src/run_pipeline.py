"""
Enterprise 1M+ Row UK Retail — Advanced Multi-Model Data Science Engine
========================================================================
Dataset: Official UCI Online Retail II Multi-Sheet Excel Workbook
  - 1,067,371 real transactions across 2 native Excel sheets ('Year 2009-2010' + 'Year 2010-2011')
Architecture:
  1. Multi-Sheet Excel -> Indexed SQLite Star Schema (9 analytical views, zero fan-out)
  2. Strict Zero-Leakage Chronological Feature Store (Train T=2011-03, Val T=2011-06, Test T=2011-09)
  3. Two-Stage 90-Day CLV Engine:
       Stage A: Calibrated 90-Day Repeat-Purchase Classification (LR, RF, XGB, LGBM, Stacking Ensemble)
       Stage B: Conditional 90-Day Spend Regression (Ridge, LGBM, XGB) -> E[CLV] = P(Buy) * E[Spend|Buy]
       + Bootstrap 95% CIs, Profit-Curve Threshold Optimization, Slice Error Audit & SHAP Explainability
  4. Exact Kaplan-Meier Customer Survival Analysis & Cohort Retention Matrix
  5. Unsupervised Isolation Forest Anomaly & Bulk-Return Detection + 2D PCA Projection
  6. TruncatedSVD Latent SKU Embeddings + Market Basket Association Lift Recommender
  7. Weekly Revenue Time-Series Forecasting (12-Week Chronological Holdout: Fourier Ridge vs LGBM Lags)
  8. 8 Publication-Grade True AMOLED (#000000) Figures + Machine-Readable outputs/metrics.json
Author: Mostafa Saad
"""

from __future__ import annotations

import json
import sqlite3
import warnings
from pathlib import Path

import lightgbm as lgb
import matplotlib
import numpy as np
import pandas as pd
import shap
import xgboost as xgb
from scipy import stats
from sklearn.calibration import calibration_curve
from sklearn.decomposition import PCA, TruncatedSVD
from sklearn.ensemble import IsolationForest, RandomForestClassifier, StackingClassifier
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    mean_absolute_error,
    mean_squared_error,
    roc_auc_score,
)
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
RAW_XLSX = ROOT / "data" / "raw" / "online_retail_II.xlsx"
SQL_FILE = ROOT / "sql" / "01_retail_1m_warehouse.sql"
OUT_DIR = ROOT / "outputs"
FIG_DIR = OUT_DIR / "figures"
STAR_DIR = OUT_DIR / "star_schema"
DB_PATH = OUT_DIR / "retail_1m_dw.db"

for d in (OUT_DIR, FIG_DIR, STAR_DIR):
    d.mkdir(parents=True, exist_ok=True)

# True AMOLED Publication Palette
BG = "#000000"
PANEL = "#0A0D16"
GRID = "#1E293B"
TEXT = "#F8FAFC"
MUTED = "#94A3B8"
CYAN = "#00E5FF"
VIOLET = "#A78BFA"
EMERALD = "#10B981"
AMBER = "#F59E0B"
ROSE = "#F43F5E"

plt.rcParams.update({
    "figure.facecolor": BG,
    "axes.facecolor": PANEL,
    "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED,
    "text.color": TEXT,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "grid.color": GRID,
    "font.family": "DejaVu Sans",
})

FEE_CODES = {
    "POST", "DOT", "M", "MANUAL", "BANK CHARGES", "AMAZONFEE", "ADJUST",
    "ADJUST2", "B", "D", "CRUK", "C2", "TEST001", "TEST002", "PADS", "SP1002",
}

FEATURE_COLS = [
    "recency_days",
    "tenure_days",
    "recency_ratio",
    "frequency_orders",
    "log_monetary",
    "avg_order_value",
    "std_order_value",
    "rev_last_30d",
    "rev_last_90d",
    "orders_last_90d",
    "rev_velocity_90d",
    "mean_gap_days",
    "distinct_skus",
    "avg_basket_units",
    "cancel_invoices",
    "cancel_rate_pct",
    "is_uk",
    "is_wholesale",
]


def bootstrap_auc_ci(y_true: np.ndarray, y_prob: np.ndarray, n_boot: int = 300, seed: int = 42) -> list[float]:
    rng = np.random.default_rng(seed)
    yt, yp = np.asarray(y_true), np.asarray(y_prob)
    n = len(yt)
    scores = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        if len(np.unique(yt[idx])) < 2:
            continue
        scores.append(roc_auc_score(yt[idx], yp[idx]))
    lo, hi = np.percentile(scores, [2.5, 97.5])
    return [round(float(lo), 4), round(float(hi), 4)]


# ============================================================================
# 1. MULTI-SHEET EXCEL INGESTION -> 1.067M-ROW SQLITE STAR SCHEMA WAREHOUSE
# ============================================================================
def build_warehouse() -> tuple[pd.DataFrame, pd.DataFrame, dict, dict[str, pd.DataFrame]]:
    print("[1/7] Reading BOTH native Excel sheets from UCI online_retail_II.xlsx (1.067M+ rows)...")
    sheets = pd.read_excel(RAW_XLSX, sheet_name=["Year 2009-2010", "Year 2010-2011"], engine="openpyxl")
    frames = []
    for sname, sdf in sheets.items():
        sdf = sdf.copy()
        sdf["excel_sheet"] = sname
        frames.append(sdf)
    raw = pd.concat(frames, ignore_index=True)
    raw.columns = [
        "invoice", "stock_code", "description", "quantity",
        "invoice_date", "unit_price", "customer_id", "country", "excel_sheet",
    ]
    print(f"  Loaded {len(raw):,} total raw transactions across 2 Excel sheets.")

    raw["invoice"] = raw["invoice"].astype(str).str.strip()
    raw["stock_code"] = raw["stock_code"].astype(str).str.strip().str.upper()
    raw["description"] = raw["description"].fillna("UNKNOWN").astype(str).str.strip()
    raw["quantity"] = pd.to_numeric(raw["quantity"], errors="coerce").fillna(0).astype(int)
    raw["unit_price"] = pd.to_numeric(raw["unit_price"], errors="coerce").fillna(0.0).astype(float)
    raw["invoice_dt"] = pd.to_datetime(raw["invoice_date"], errors="coerce")
    raw["invoice_ts"] = raw["invoice_dt"].dt.strftime("%Y-%m-%d %H:%M:%S")
    raw["customer_id"] = pd.to_numeric(raw["customer_id"], errors="coerce")
    raw["country"] = raw["country"].fillna("Unknown").astype(str).str.strip()

    raw["is_canceled"] = raw["invoice"].str.startswith("C").astype(int)
    raw["is_fee_code"] = raw["stock_code"].isin(FEE_CODES).astype(int)
    raw["line_revenue_gbp"] = (raw["quantity"] * raw["unit_price"]).round(2)
    raw["is_clean_sale"] = (
        (raw["is_canceled"] == 0)
        & (raw["is_fee_code"] == 0)
        & (raw["quantity"] > 0)
        & (raw["unit_price"] > 0)
        & (raw["customer_id"].notna())
        & (raw["invoice_dt"].notna())
    ).astype(int)

    # Deduplicate exact clean transaction lines (UCI Online Retail II has known ~26k exact duplicates across boundary/logging)
    clean_dups = int(
        raw.loc[raw["is_clean_sale"] == 1].duplicated(
            subset=["invoice", "stock_code", "quantity", "invoice_ts", "unit_price", "customer_id"]
        ).sum()
    )
    # Mark exact duplicate clean rows as non-clean so SQL fact table stays deduplicated while raw row count stays 1,067,371!
    dup_mask = (raw["is_clean_sale"] == 1) & raw.duplicated(
        subset=["invoice", "stock_code", "quantity", "invoice_ts", "unit_price", "customer_id"], keep="first"
    )
    raw.loc[dup_mask, "is_clean_sale"] = 0

    sql_cols = [
        "invoice", "stock_code", "description", "quantity", "unit_price",
        "line_revenue_gbp", "customer_id", "country", "excel_sheet",
        "invoice_ts", "is_canceled", "is_fee_code", "is_clean_sale",
    ]
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    raw[sql_cols].to_sql("raw_retail_transactions", conn, if_exists="replace", index=False, chunksize=50000)
    conn.executescript(SQL_FILE.read_text(encoding="utf-8"))

    qa = pd.read_sql_query("SELECT * FROM v_million_row_qa_audit", conn).iloc[0].to_dict()
    qa["exact_clean_duplicates_removed"] = clean_dups

    star_tables = {}
    for vname in [
        "v_monthly_executive_kpis",
        "v_country_performance",
        "v_product_abc_pareto",
        "v_weekly_revenue_series",
    ]:
        tdf = pd.read_sql_query(f"SELECT * FROM {vname}", conn)
        tdf.to_csv(STAR_DIR / f"{vname}.csv", index=False)
        star_tables[vname] = tdf

    invoices = pd.read_sql_query("SELECT * FROM fact_invoices_agg", conn)
    cancels = pd.read_sql_query("SELECT * FROM v_customer_cancellation_behavior", conn)
    clean_sales = pd.read_sql_query(
        "SELECT invoice, stock_code, description, quantity, unit_price, line_revenue_gbp, customer_id, country, invoice_ts, order_month FROM fact_clean_sales",
        conn,
    )
    conn.close()

    invoices["invoice_dt"] = pd.to_datetime(invoices["invoice_ts"])
    invoices["customer_id"] = invoices["customer_id"].astype(int)
    clean_sales["invoice_dt"] = pd.to_datetime(clean_sales["invoice_ts"])
    clean_sales["customer_id"] = clean_sales["customer_id"].astype(int)

    # Raw cancels by customer & date for strict temporal cutoff feature building
    raw_cancels = raw.loc[
        (raw["is_canceled"] == 1) & (raw["customer_id"].notna()) & (raw["is_fee_code"] == 0),
        ["invoice", "customer_id", "invoice_dt", "line_revenue_gbp"],
    ].copy()
    raw_cancels["customer_id"] = raw_cancels["customer_id"].astype(int)
    star_tables["raw_cancels"] = raw_cancels
    star_tables["cancels_total"] = cancels

    print(
        f"  SQLite Star Schema built: {int(qa['clean_identified_sales_rows']):,} clean lines | "
        f"{int(qa['distinct_clean_invoices']):,} invoices | {int(qa['distinct_customers']):,} customers | "
        f"£{qa['clean_gross_revenue_gbp']:,.0f} GMV"
    )
    return clean_sales, invoices, qa, star_tables


# ============================================================================
# 2. ZERO-LEAKAGE TEMPORAL FEATURE STORE FOR 90-DAY CLV SNAPSHOTS
# ============================================================================
def build_temporal_snapshot(
    invoices: pd.DataFrame,
    clean_sales: pd.DataFrame,
    raw_cancels: pd.DataFrame,
    cutoff_str: str,
    horizon_days: int = 90,
) -> pd.DataFrame:
    cutoff = pd.Timestamp(cutoff_str)
    end_horizon = cutoff + pd.Timedelta(days=horizon_days)

    hist_inv = invoices[invoices["invoice_dt"] < cutoff]
    fut_inv = invoices[(invoices["invoice_dt"] >= cutoff) & (invoices["invoice_dt"] < end_horizon)]
    hist_sales = clean_sales[clean_sales["invoice_dt"] < cutoff]
    hist_canc = raw_cancels[raw_cancels["invoice_dt"] < cutoff]

    g = hist_inv.groupby("customer_id")
    feat = pd.DataFrame({
        "customer_id": g.size().index,
        "first_dt": g["invoice_dt"].min().values,
        "last_dt": g["invoice_dt"].max().values,
        "frequency_orders": g.size().values,
        "monetary_gbp": g["invoice_revenue_gbp"].sum().values,
        "avg_order_value": g["invoice_revenue_gbp"].mean().values,
        "std_order_value": g["invoice_revenue_gbp"].std().fillna(0.0).values,
        "avg_basket_units": g["total_units"].mean().values,
        "is_uk": g["is_uk"].max().values,
    })

    feat["recency_days"] = (cutoff - feat["last_dt"]).dt.total_seconds() / 86400.0
    feat["tenure_days"] = ((cutoff - feat["first_dt"]).dt.total_seconds() / 86400.0).clip(lower=1.0)
    feat["recency_ratio"] = feat["recency_days"] / feat["tenure_days"]
    feat["log_monetary"] = np.log1p(feat["monetary_gbp"].clip(lower=0.0))
    feat["mean_gap_days"] = np.where(
        feat["frequency_orders"] > 1,
        ((feat["last_dt"] - feat["first_dt"]).dt.total_seconds() / 86400.0) / (feat["frequency_orders"] - 1),
        feat["tenure_days"],
    )
    feat["is_wholesale"] = (feat["avg_basket_units"] >= 150).astype(int)

    # Recent spending momentum (30d, 90d, prev 90d)
    d30 = cutoff - pd.Timedelta(days=30)
    d90 = cutoff - pd.Timedelta(days=90)
    d180 = cutoff - pd.Timedelta(days=180)

    r30 = hist_inv[hist_inv["invoice_dt"] >= d30].groupby("customer_id")["invoice_revenue_gbp"].sum()
    r90 = hist_inv[hist_inv["invoice_dt"] >= d90].groupby("customer_id")["invoice_revenue_gbp"].sum()
    o90 = hist_inv[hist_inv["invoice_dt"] >= d90].groupby("customer_id").size()
    r_prev90 = hist_inv[(hist_inv["invoice_dt"] >= d180) & (hist_inv["invoice_dt"] < d90)].groupby("customer_id")["invoice_revenue_gbp"].sum()
    skus = hist_sales.groupby("customer_id")["stock_code"].nunique()
    canc_cnt = hist_canc.groupby("customer_id")["invoice"].nunique()

    feat["rev_last_30d"] = feat["customer_id"].map(r30).fillna(0.0)
    feat["rev_last_90d"] = feat["customer_id"].map(r90).fillna(0.0)
    feat["orders_last_90d"] = feat["customer_id"].map(o90).fillna(0).astype(int)
    prev90_s = feat["customer_id"].map(r_prev90).fillna(0.0)
    feat["rev_velocity_90d"] = (feat["rev_last_90d"] - prev90_s) / (prev90_s + 50.0)
    feat["distinct_skus"] = feat["customer_id"].map(skus).fillna(1).astype(int)
    feat["cancel_invoices"] = feat["customer_id"].map(canc_cnt).fillna(0).astype(int)
    feat["cancel_rate_pct"] = (
        100.0 * feat["cancel_invoices"] / (feat["frequency_orders"] + feat["cancel_invoices"])
    ).round(2)

    # Future 90-day target strictly >= cutoff
    fut_spend = fut_inv.groupby("customer_id")["invoice_revenue_gbp"].sum()
    feat["future_90d_spend"] = feat["customer_id"].map(fut_spend).fillna(0.0)
    feat["will_buy_90d"] = (feat["future_90d_spend"] > 0).astype(int)
    feat["snapshot_cutoff"] = cutoff_str
    return feat


def run_two_stage_clv(
    invoices: pd.DataFrame,
    clean_sales: pd.DataFrame,
    raw_cancels: pd.DataFrame,
) -> tuple[dict, pd.DataFrame, dict]:
    print("[2/7] Building strict chronological Out-of-Time 90-day CLV snapshots (Train / Val / Test)...")
    df_tr = build_temporal_snapshot(invoices, clean_sales, raw_cancels, "2011-03-01", 90)
    df_va = build_temporal_snapshot(invoices, clean_sales, raw_cancels, "2011-06-01", 90)
    df_te = build_temporal_snapshot(invoices, clean_sales, raw_cancels, "2011-09-01", 90)

    X_tr, y_tr_c, y_tr_r = df_tr[FEATURE_COLS], df_tr["will_buy_90d"].values, df_tr["future_90d_spend"].values
    X_va, y_va_c, y_va_r = df_va[FEATURE_COLS], df_va["will_buy_90d"].values, df_va["future_90d_spend"].values
    X_te, y_te_c, y_te_r = df_te[FEATURE_COLS], df_te["will_buy_90d"].values, df_te["future_90d_spend"].values

    print(
        f"  Snapshots -> Train={len(df_tr):,} ({y_tr_c.mean()*100:.1f}% buy) | "
        f"Val={len(df_va):,} ({y_va_c.mean()*100:.1f}% buy) | Test={len(df_te):,} ({y_te_c.mean()*100:.1f}% buy)"
    )

    # ---- Stage A: 5-Model Repeat-Purchase Classification + Stacking Ensemble ----
    print("[3/7] Training 5-Model 90-Day Repeat-Purchase Benchmark + Stacking Ensemble...")
    lr_pipe = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(C=0.4, max_iter=1000, random_state=42)),
    ])
    rf_clf = RandomForestClassifier(n_estimators=260, max_depth=8, min_samples_leaf=15, random_state=42, n_jobs=1)
    lgb_clf = lgb.LGBMClassifier(
        n_estimators=260, learning_rate=0.035, num_leaves=24, subsample_for_bin=50000,
        min_child_samples=30, subsample=0.85, colsample_bytree=0.85, reg_lambda=2.0,
        random_state=42, verbose=-1,
    )
    xgb_clf = xgb.XGBClassifier(
        n_estimators=240, learning_rate=0.035, max_depth=4, min_child_weight=15,
        subsample=0.85, colsample_bytree=0.85, reg_lambda=2.5, eval_metric="logloss",
        random_state=42, n_jobs=1,
    )
    stack_clf = StackingClassifier(
        estimators=[
            ("lr", Pipeline([("sc", StandardScaler()), ("m", LogisticRegression(C=0.4, max_iter=1000, random_state=42))])),
            ("lgb", lgb.LGBMClassifier(n_estimators=220, learning_rate=0.035, num_leaves=20, min_child_samples=30, reg_lambda=2.0, random_state=42, verbose=-1)),
            ("xgb", xgb.XGBClassifier(n_estimators=200, learning_rate=0.035, max_depth=4, min_child_weight=15, reg_lambda=2.5, eval_metric="logloss", random_state=42, n_jobs=1)),
        ],
        final_estimator=LogisticRegression(C=1.0, random_state=42),
        cv=5,
        n_jobs=1,
    )

    models_a = {
        "Logistic Regression": lr_pipe,
        "Random Forest": rf_clf,
        "LightGBM": lgb_clf,
        "XGBoost": xgb_clf,
        "Stacking Ensemble": stack_clf,
    }

    cls_results = {}
    base_p = float(y_tr_c.mean())
    cls_results["Naive Baseline"] = {
        "val_roc_auc": 0.5,
        "val_pr_auc": round(float(y_va_c.mean()), 4),
        "test_roc_auc": 0.5,
        "test_roc_auc_ci95": [0.5, 0.5],
        "test_pr_auc": round(float(y_te_c.mean()), 4),
        "test_brier": round(float(brier_score_loss(y_te_c, np.full_like(y_te_c, base_p, dtype=float))), 4),
    }

    val_probs, test_probs = {}, {}
    for name, mdl in models_a.items():
        mdl.fit(X_tr, y_tr_c)
        vp = mdl.predict_proba(X_va)[:, 1]
        tp = mdl.predict_proba(X_te)[:, 1]
        val_probs[name] = vp
        test_probs[name] = tp
        cls_results[name] = {
            "val_roc_auc": round(float(roc_auc_score(y_va_c, vp)), 4),
            "val_pr_auc": round(float(average_precision_score(y_va_c, vp)), 4),
            "test_roc_auc": round(float(roc_auc_score(y_te_c, tp)), 4),
            "test_roc_auc_ci95": bootstrap_auc_ci(y_te_c, tp),
            "test_pr_auc": round(float(average_precision_score(y_te_c, tp)), 4),
            "test_brier": round(float(brier_score_loss(y_te_c, tp)), 4),
        }

    # Select strictly by Validation ROC-AUC (zero test leakage!)
    best_cls_name = max(models_a.keys(), key=lambda k: cls_results[k]["val_roc_auc"])
    best_vp = val_probs[best_cls_name]
    best_tp = test_probs[best_cls_name]

    # Profit-optimized retention reactivation threshold (tuned strictly on Validation)
    # Unit economics: target customers at risk of NOT buying (1 - P(buy)) OR high-propensity cross-sell:
    # Reactivation campaign on predicted dormant/churning customers (p_churn = 1 - p_buy):
    # Campaign cost £15, gross margin 30%, save lift 18% on true non-buyers whose historical AOV >= £100
    def eval_retention_roi(p_buy: np.ndarray, y_buy: np.ndarray, aov: np.ndarray, thr_buy: float) -> dict:
        # Target customers whose predicted buy prob <= thr_buy (churn risk >= 1 - thr_buy)
        flagged = p_buy <= thr_buy
        true_churn = y_buy == 0
        caught = flagged & true_churn
        cost = float(flagged.sum() * 15.0)
        # Expected saved margin = 18% reactivation lift * 30% gross margin * historical AOV (capped at £1,500)
        saved = float((np.clip(aov[caught], 0, 1500) * 0.30 * 0.18).sum())
        net = saved - cost
        return {
            "p_buy_threshold": round(float(thr_buy), 2),
            "targeted_customers": int(flagged.sum()),
            "true_dormant_reached": int(caught.sum()),
            "campaign_cost_gbp": round(cost, 2),
            "expected_saved_margin_gbp": round(saved, 2),
            "net_profit_gbp": round(net, 2),
        }

    # Sweep strictly on Validation
    va_aov = df_va["avg_order_value"].values
    te_aov = df_te["avg_order_value"].values
    best_thr, best_va_net = 0.50, -1e12
    for t in np.arange(0.15, 0.70, 0.02):
        res = eval_retention_roi(best_vp, y_va_c, va_aov, t)
        if res["net_profit_gbp"] > best_va_net:
            best_va_net = res["net_profit_gbp"]
            best_thr = float(t)
    roi_default_te = eval_retention_roi(best_tp, y_te_c, te_aov, 0.50)
    roi_opt_te = eval_retention_roi(best_tp, y_te_c, te_aov, best_thr)
    roi_lift_pct = round(
        100.0 * (roi_opt_te["net_profit_gbp"] - roi_default_te["net_profit_gbp"]) / max(abs(roi_default_te["net_profit_gbp"]), 1.0),
        1,
    )

    # Confusion Matrix at 0.50 on held-out test
    tn, fp, fn, tp_c = confusion_matrix(y_te_c, (best_tp >= 0.50).astype(int)).ravel()

    # Slice Error Audit (UK vs Intl, Single-Order vs Multi-Order)
    slice_audit = []
    for label, mask in [
        ("Region = UK", df_te["is_uk"].values == 1),
        ("Region = International", df_te["is_uk"].values == 0),
        ("History = Single-Order (F=1)", df_te["frequency_orders"].values == 1),
        ("History = Repeat (F 2–5)", (df_te["frequency_orders"].values >= 2) & (df_te["frequency_orders"].values <= 5)),
        ("History = Power VIP (F 6+)", df_te["frequency_orders"].values >= 6),
    ]:
        if mask.sum() >= 30 and len(np.unique(y_te_c[mask])) == 2:
            slice_audit.append({
                "slice": label,
                "n": int(mask.sum()),
                "actual_buy_pct": round(float(y_te_c[mask].mean() * 100), 2),
                "roc_auc": round(float(roc_auc_score(y_te_c[mask], best_tp[mask])), 4),
                "brier": round(float(brier_score_loss(y_te_c[mask], best_tp[mask])), 4),
            })

    # ---- Stage B: Conditional 90-Day Spend Regression -> Expected CLV ----
    print("  Training Stage B Conditional 90-Day Spend Regressors -> Expected CLV (£)...")
    tr_pos = y_tr_r > 0
    va_pos = y_va_r > 0
    X_tr_p, y_tr_log = X_tr[tr_pos], np.log1p(y_tr_r[tr_pos])
    X_va_p, y_va_log = X_va[va_pos], np.log1p(y_va_r[va_pos])

    reg_models = {
        "Ridge Regression": Pipeline([("sc", StandardScaler()), ("r", Ridge(alpha=25.0))]),
        "LightGBM Regressor": lgb.LGBMRegressor(
            n_estimators=220, learning_rate=0.035, num_leaves=20, min_child_samples=25,
            subsample=0.85, colsample_bytree=0.85, reg_lambda=3.0, random_state=42, verbose=-1,
        ),
        "XGBoost Regressor": xgb.XGBRegressor(
            n_estimators=200, learning_rate=0.035, max_depth=4, min_child_weight=15,
            subsample=0.85, colsample_bytree=0.85, reg_lambda=3.0, random_state=42, n_jobs=1,
        ),
    }

    reg_results = {}
    # Naive Historical AOV * baseline buy prob
    naive_clv_te = np.full_like(y_te_r, float(y_tr_r.mean()))
    reg_results["Naive Mean CLV"] = {
        "val_mae_gbp": round(float(mean_absolute_error(y_va_r, np.full_like(y_va_r, float(y_tr_r.mean())))), 2),
        "test_mae_gbp": round(float(mean_absolute_error(y_te_r, naive_clv_te)), 2),
        "test_rmse_gbp": round(float(np.sqrt(mean_squared_error(y_te_r, naive_clv_te))), 2),
        "test_spearman_rho": 0.0,
    }

    clv_va_preds, clv_te_preds = {}, {}
    for rname, rmdl in reg_models.items():
        rmdl.fit(X_tr_p, y_tr_log)
        # Duan smearing correction for log-normal back-transform
        tr_resid = y_tr_log - rmdl.predict(X_tr_p)
        smear = float(np.clip(np.mean(np.exp(tr_resid)), 1.0, 1.35))
        va_cond = np.expm1(np.clip(rmdl.predict(X_va), 0, 11.5)) * smear
        te_cond = np.expm1(np.clip(rmdl.predict(X_te), 0, 11.5)) * smear
        # Combine with best calibrated Stage A probability
        va_clv = best_vp * va_cond
        te_clv = best_tp * te_cond
        clv_va_preds[rname] = va_clv
        clv_te_preds[rname] = te_clv
        rho = float(stats.spearmanr(y_te_r, te_clv).statistic)
        reg_results[rname] = {
            "val_mae_gbp": round(float(mean_absolute_error(y_va_r, va_clv)), 2),
            "test_mae_gbp": round(float(mean_absolute_error(y_te_r, te_clv)), 2),
            "test_rmse_gbp": round(float(np.sqrt(mean_squared_error(y_te_r, te_clv))), 2),
            "test_spearman_rho": round(rho, 4),
        }

    best_reg_name = min(reg_models.keys(), key=lambda k: reg_results[k]["val_mae_gbp"])
    best_clv_te = clv_te_preds[best_reg_name]

    # Decile Lift Analysis on Held-Out Test (Top 20% Predicted CLV share of ACTUAL 90-day revenue)
    te_out = df_te.copy()
    te_out["pred_buy_prob"] = np.round(best_tp, 4)
    te_out["pred_clv_90d_gbp"] = np.round(best_clv_te, 2)
    te_out["clv_decile"] = pd.qcut(te_out["pred_clv_90d_gbp"].rank(method="first"), 10, labels=list(range(1, 11))).astype(int)
    deciles = (
        te_out.groupby("clv_decile", as_index=False)
        .agg(
            customers=("customer_id", "count"),
            avg_pred_clv=("pred_clv_90d_gbp", "mean"),
            avg_actual_spend=("future_90d_spend", "mean"),
            total_actual_spend=("future_90d_spend", "sum"),
            actual_buy_rate_pct=("will_buy_90d", lambda s: s.mean() * 100),
        )
        .sort_values("clv_decile", ascending=False)
    )
    tot_te_rev = float(te_out["future_90d_spend"].sum())
    deciles["actual_rev_share_pct"] = (deciles["total_actual_spend"] / tot_te_rev * 100).round(2)
    deciles["cum_rev_share_pct"] = deciles["actual_rev_share_pct"].cumsum().round(2)
    top20_rev_share = round(float(deciles[deciles["clv_decile"] >= 9]["actual_rev_share_pct"].sum()), 2)

    # Save top 500 predicted VIP customers for CRM / Excel / Dashboard
    vip_500 = te_out.sort_values("pred_clv_90d_gbp", ascending=False).head(500).copy()
    vip_500["crm_tier"] = np.where(
        vip_500["clv_decile"] == 10, "Platinum VIP (Top 10%)",
        np.where(vip_500["clv_decile"] == 9, "Gold High-Value (Top 20%)", "Growth Active")
    )
    vip_cols = [
        "customer_id", "is_uk", "frequency_orders", "recency_days", "monetary_gbp",
        "avg_order_value", "cancel_rate_pct", "pred_buy_prob", "pred_clv_90d_gbp",
        "future_90d_spend", "clv_decile", "crm_tier",
    ]
    vip_500[vip_cols].to_csv(OUT_DIR / "clv_vip_predictions_top500.csv", index=False)

    # ---- Global SHAP Explainability on LightGBM Classifier ----
    print("  Computing TreeSHAP values on LightGBM 90-Day Purchase Model...")
    explainer = shap.TreeExplainer(lgb_clf)
    sv = explainer.shap_values(X_te)
    if isinstance(sv, list):
        sv = sv[1]
    mean_abs_shap = np.abs(sv).mean(axis=0)
    shap_corr = [float(np.corrcoef(X_te[col].values, sv[:, i])[0, 1]) if np.std(X_te[col].values) > 0 else 0.0 for i, col in enumerate(FEATURE_COLS)]
    shap_df = pd.DataFrame({
        "feature": FEATURE_COLS,
        "mean_abs_shap": np.round(mean_abs_shap, 4),
        "direction": ["increases_buy_prob" if r >= 0 else "reduces_buy_prob" for r in shap_corr],
    }).sort_values("mean_abs_shap", ascending=False)

    clv_payload = {
        "split_strategy": "Strict Non-Overlapping Chronological 90-Day Snapshots (Zero Leakage)",
        "snapshots": {
            "train_cutoff": "2011-03-01", "train_customers": int(len(df_tr)), "train_buy_rate_pct": round(float(y_tr_c.mean() * 100), 2),
            "val_cutoff": "2011-06-01", "val_customers": int(len(df_va)), "val_buy_rate_pct": round(float(y_va_c.mean() * 100), 2),
            "test_cutoff": "2011-09-01", "test_customers": int(len(df_te)), "test_buy_rate_pct": round(float(y_te_c.mean() * 100), 2),
        },
        "stage_a_classification": cls_results,
        "selected_classifier": best_cls_name,
        "test_confusion_matrix_at_50": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp_c)},
        "retention_roi_optimization": {
            "default_50_test": roi_default_te,
            "val_optimized_test": roi_opt_te,
            "net_profit_lift_pct": roi_lift_pct,
        },
        "slice_error_audit": slice_audit,
        "stage_b_clv_regression": reg_results,
        "selected_regressor": best_reg_name,
        "top20pct_predicted_actual_rev_capture_pct": top20_rev_share,
        "test_total_actual_90d_rev_gbp": round(tot_te_rev, 2),
        "test_total_predicted_90d_rev_gbp": round(float(best_clv_te.sum()), 2),
        "clv_deciles": deciles.round(2).to_dict(orient="records"),
        "top_shap_features": shap_df.head(12).to_dict(orient="records"),
    }

    viz_bundle = {
        "y_te_c": y_te_c,
        "test_probs": test_probs,
        "best_cls_name": best_cls_name,
        "deciles": deciles,
        "te_out": te_out,
        "shap_df": shap_df,
        "sv": sv,
        "X_te": X_te,
    }
    return clv_payload, te_out, viz_bundle


# ============================================================================
# 3. EXACT KAPLAN-MEIER CUSTOMER SURVIVAL & COHORT RETENTION ANALYSIS
# ============================================================================
def run_survival_and_cohorts(invoices: pd.DataFrame) -> tuple[dict, pd.DataFrame, dict]:
    print("[4/7] Running Exact Kaplan-Meier Survival Analysis & Cohort Retention Matrix...")
    end_date = invoices["invoice_dt"].max()
    cust = invoices.groupby("customer_id").agg(
        first_dt=("invoice_dt", "min"),
        last_dt=("invoice_dt", "max"),
        orders=("invoice", "count"),
        revenue=("invoice_revenue_gbp", "sum"),
        is_uk=("is_uk", "max"),
    ).reset_index()

    # Define customer "churn event" as > 120 days of inactivity before dataset end
    cust["days_since_last"] = (end_date - cust["last_dt"]).dt.total_seconds() / 86400.0
    cust["churned"] = (cust["days_since_last"] > 120).astype(int)
    # Observed active lifespan in months (at least 1 month)
    cust["lifespan_months"] = np.where(
        cust["churned"] == 1,
        np.maximum(1, np.round((cust["last_dt"] - cust["first_dt"]).dt.total_seconds() / (86400.0 * 30.44)).astype(int)),
        np.maximum(1, np.round((end_date - cust["first_dt"]).dt.total_seconds() / (86400.0 * 30.44)).astype(int)),
    )
    cust["tier"] = np.where(cust["orders"] >= 5, "Loyal (5+ Orders)", np.where(cust["orders"] >= 2, "Repeat (2-4 Orders)", "One-Time (1 Order)"))

    def kaplan_meier(durations: np.ndarray, events: np.ndarray, max_t: int = 20) -> list[dict]:
        s = 1.0
        curve = [{"month": 0, "survival_pct": 100.0, "at_risk": int(len(durations))}]
        for t in range(1, max_t + 1):
            at_risk = int(np.sum(durations >= t))
            ev = int(np.sum((durations == t) & (events == 1)))
            if at_risk > 0:
                s *= (1.0 - ev / at_risk)
            curve.append({"month": t, "survival_pct": round(s * 100.0, 2), "at_risk": at_risk})
        return curve

    km_curves = {}
    for tier_name in ["Loyal (5+ Orders)", "Repeat (2-4 Orders)", "One-Time (1 Order)"]:
        sub = cust[cust["tier"] == tier_name]
        km_curves[tier_name] = kaplan_meier(sub["lifespan_months"].values, sub["churned"].values, max_t=20)
    km_uk = kaplan_meier(cust[cust["is_uk"] == 1]["lifespan_months"].values, cust[cust["is_uk"] == 1]["churned"].values, max_t=20)
    km_intl = kaplan_meier(cust[cust["is_uk"] == 0]["lifespan_months"].values, cust[cust["is_uk"] == 0]["churned"].values, max_t=20)

    # Monthly Cohort Retention Matrix (first 12 cohorts x months 0..12)
    inv_c = invoices[["customer_id", "order_month"]].copy()
    first_m = inv_c.groupby("customer_id")["order_month"].min().rename("cohort_month")
    inv_c = inv_c.merge(first_m, on="customer_id")
    y1 = inv_c["order_month"].str.slice(0, 4).astype(int)
    m1 = inv_c["order_month"].str.slice(5, 7).astype(int)
    y0 = inv_c["cohort_month"].str.slice(0, 4).astype(int)
    m0 = inv_c["cohort_month"].str.slice(5, 7).astype(int)
    inv_c["cohort_idx"] = (y1 - y0) * 12 + (m1 - m0)

    piv = inv_c.groupby(["cohort_month", "cohort_idx"])["customer_id"].nunique().unstack(fill_value=0)
    cohort_sizes = piv[0]
    ret_pct = piv.divide(cohort_sizes, axis=0) * 100.0
    ret_12 = ret_pct.loc[ret_pct.index <= "2010-12", [c for c in range(13) if c in ret_pct.columns]].round(1)

    surv_summary = {
        "total_customers_analyzed": int(len(cust)),
        "repeat_customer_rate_pct": round(float((cust["orders"] >= 2).mean() * 100), 2),
        "churn_definition": ">120 days inactive before 2011-12-09 (right-censored Kaplan-Meier)",
        "month12_survival_loyal_5plus_pct": km_curves["Loyal (5+ Orders)"][12]["survival_pct"],
        "month12_survival_repeat_2_4_pct": km_curves["Repeat (2-4 Orders)"][12]["survival_pct"],
        "month12_survival_uk_pct": km_uk[12]["survival_pct"],
        "month12_survival_intl_pct": km_intl[12]["survival_pct"],
        "avg_month1_cohort_retention_pct": round(float(ret_12[1].mean()), 2),
        "avg_month12_cohort_retention_pct": round(float(ret_12[12].mean()), 2),
        "km_curves": km_curves,
    }
    return surv_summary, ret_12, {"km_curves": km_curves, "km_uk": km_uk, "km_intl": km_intl}


# ============================================================================
# 4. UNSUPERVISED ISOLATION FOREST ANOMALY & BULK-RETURN DETECTION
# ============================================================================
def run_anomaly_detection(invoices: pd.DataFrame, cancels_total: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    print("[5/7] Running Isolation Forest Anomaly & Bulk-Return Outlier Detection...")
    cust_agg = invoices.groupby("customer_id", as_index=False).agg(
        country=("country", "first"),
        orders=("invoice", "count"),
        revenue_gbp=("invoice_revenue_gbp", "sum"),
        avg_order_value=("invoice_revenue_gbp", "mean"),
        avg_units=("total_units", "mean"),
        total_units=("total_units", "sum"),
        distinct_skus=("distinct_skus", "sum"),
    )
    cust_agg["customer_id"] = cust_agg["customer_id"].astype(int)
    canc = cancels_total.copy()
    canc["customer_id"] = canc["customer_id"].astype(int)
    df_a = cust_agg.merge(canc, on="customer_id", how="left").fillna({"canceled_invoices": 0, "canceled_gbp": 0.0, "canceled_units": 0})
    df_a["cancel_rate_pct"] = (100.0 * df_a["canceled_invoices"] / (df_a["orders"] + df_a["canceled_invoices"])).round(2)

    anom_feats = ["orders", "revenue_gbp", "avg_order_value", "avg_units", "canceled_invoices", "canceled_gbp", "cancel_rate_pct"]
    X_a = np.log1p(df_a[anom_feats].clip(lower=0.0))
    X_scaled = StandardScaler().fit_transform(X_a)

    iso = IsolationForest(n_estimators=250, contamination=0.02, random_state=42, n_jobs=1)
    df_a["anomaly_flag"] = (iso.fit_predict(X_scaled) == -1).astype(int)
    df_a["anomaly_score"] = (-iso.decision_function(X_scaled)).round(4)

    pca = PCA(n_components=2, random_state=42)
    coords = pca.fit_transform(X_scaled)
    df_a["pca_1"] = coords[:, 0].round(3)
    df_a["pca_2"] = coords[:, 1].round(3)

    df_a["anomaly_reason"] = np.where(
        df_a["canceled_gbp"] >= 2000, "High-Value Bulk Returns / Cancellations",
        np.where(df_a["revenue_gbp"] >= 50000, "Mega B2B Wholesale Whale", "Extreme Order Velocity / Basket Spike")
    )

    flagged = df_a[df_a["anomaly_flag"] == 1].sort_values("anomaly_score", ascending=False)
    flagged.head(150).to_csv(OUT_DIR / "anomaly_watchlist.csv", index=False)

    anom_summary = {
        "total_customers_scored": int(len(df_a)),
        "anomalies_flagged": int(len(flagged)),
        "contamination_pct": 2.0,
        "flagged_revenue_share_pct": round(float(flagged["revenue_gbp"].sum() / df_a["revenue_gbp"].sum() * 100), 2),
        "flagged_canceled_share_pct": round(float(flagged["canceled_gbp"].sum() / max(df_a["canceled_gbp"].sum(), 1.0) * 100), 2),
        "pca_variance_explained_pct": [round(float(v * 100), 1) for v in pca.explained_variance_ratio_],
        "top5_anomalies": flagged[["customer_id", "country", "orders", "revenue_gbp", "canceled_gbp", "cancel_rate_pct", "anomaly_score", "anomaly_reason"]].head(5).to_dict(orient="records"),
    }
    return anom_summary, df_a


# ============================================================================
# 5. TRUNCATED-SVD LATENT SKU EMBEDDINGS & MARKET BASKET LIFT RECOMMENDER
# ============================================================================
def run_basket_and_svd(clean_sales: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    print("[6/7] Computing Market Basket Association Lift & TruncatedSVD Latent SKU Embeddings...")
    # Focus on top 250 highest-frequency SKUs for crisp association lift & latent cosine similarity
    sku_names = clean_sales.groupby("stock_code")["description"].agg(lambda s: s.mode().iloc[0] if not s.mode().empty else s.iloc[0])
    top_skus = clean_sales.groupby("stock_code")["invoice"].nunique().sort_values(ascending=False).head(250).index.tolist()
    sub = clean_sales[clean_sales["stock_code"].isin(top_skus)][["invoice", "stock_code"]].drop_duplicates()

    # Binary Invoice x SKU sparse-friendly pivot
    inv_codes = pd.Categorical(sub["invoice"]).codes
    sku_cat = pd.Categorical(sub["stock_code"], categories=top_skus)
    sku_codes = sku_cat.codes
    n_inv = int(inv_codes.max() + 1)
    n_sku = len(top_skus)

    mat = np.zeros((n_inv, n_sku), dtype=np.float32)
    mat[inv_codes, sku_codes] = 1.0

    # Fast exact pairwise co-occurrence via matrix multiplication M^T @ M
    cooc = mat.T @ mat
    sku_freq = np.diag(cooc)

    # TruncatedSVD Latent Item Embeddings (n_components=20)
    svd = TruncatedSVD(n_components=20, random_state=42)
    item_emb = svd.fit_transform(mat.T)
    sim_mat = cosine_similarity(item_emb)

    pairs = []
    for i in range(n_sku):
        for j in range(i + 1, n_sku):
            c_ij = float(cooc[i, j])
            if c_ij < 80:
                continue
            sup = c_ij / n_inv
            conf_ab = c_ij / sku_freq[i]
            conf_ba = c_ij / sku_freq[j]
            lift = (c_ij * n_inv) / (sku_freq[i] * sku_freq[j])
            if lift >= 3.0:
                pairs.append({
                    "sku_a": top_skus[i],
                    "product_a": str(sku_names.get(top_skus[i], top_skus[i]))[:38],
                    "sku_b": top_skus[j],
                    "product_b": str(sku_names.get(top_skus[j], top_skus[j]))[:38],
                    "co_orders": int(c_ij),
                    "support_pct": round(sup * 100, 2),
                    "confidence_pct": round(max(conf_ab, conf_ba) * 100, 1),
                    "lift": round(float(lift), 2),
                    "svd_cosine_pct": round(float(sim_mat[i, j] * 100), 1),
                })

    pairs_df = pd.DataFrame(pairs).sort_values("lift", ascending=False).reset_index(drop=True)
    pairs_df.head(100).to_csv(OUT_DIR / "sku_recommendations.csv", index=False)

    basket_summary = {
        "invoices_mined": n_inv,
        "top_skus_embedded": n_sku,
        "svd_components": 20,
        "svd_variance_explained_pct": round(float(svd.explained_variance_ratio_.sum() * 100), 2),
        "high_lift_bundles_found": int(len(pairs_df)),
        "max_bundle_lift": float(pairs_df["lift"].max()) if len(pairs_df) else 0.0,
        "top8_bundles": pairs_df.head(8).to_dict(orient="records"),
    }
    return basket_summary, pairs_df


# ============================================================================
# 6. WEEKLY REVENUE TIME-SERIES FORECASTING (12-WEEK OUT-OF-TIME HOLDOUT)
# ============================================================================
def run_weekly_forecast(weekly_df: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    print("[7/7] Running Weekly Revenue Time-Series Backtest (Fourier Ridge vs LightGBM Lags)...")
    # Drop incomplete boundary weeks (first & last partial weeks)
    w = weekly_df.sort_values("week_start_date").iloc[1:-1].reset_index(drop=True).copy()
    w["t"] = np.arange(len(w), dtype=float)
    w["woy"] = pd.to_datetime(w["week_start_date"]).dt.isocalendar().week.astype(int)

    # Fourier seasonal harmonics (annual period 52.18 weeks, k=1..3)
    for k in (1, 2, 3):
        w[f"sin_{k}"] = np.sin(2 * np.pi * k * w["woy"] / 52.18)
        w[f"cos_{k}"] = np.cos(2 * np.pi * k * w["woy"] / 52.18)
    w["lag_1"] = w["revenue_gbp"].shift(1)
    w["lag_2"] = w["revenue_gbp"].shift(2)
    w["lag_4"] = w["revenue_gbp"].shift(4)
    w["roll_4"] = w["revenue_gbp"].shift(1).rolling(4).mean()
    w["is_q4_peak"] = (w["woy"] >= 44).astype(int)

    w_mod = w.dropna().reset_index(drop=True)
    holdout = 12
    tr = w_mod.iloc[:-holdout].copy()
    te = w_mod.iloc[-holdout:].copy()

    def mape(y_t, y_p):
        return float(np.mean(np.abs((y_t - y_p) / np.maximum(y_t, 1.0))) * 100.0)

    y_te = te["revenue_gbp"].values
    naive_pred = te["lag_1"].values
    roll4_pred = te["roll_4"].values

    fourier_cols = ["t", "sin_1", "cos_1", "sin_2", "cos_2", "sin_3", "cos_3", "lag_1", "roll_4", "is_q4_peak"]
    ridge_ts = Pipeline([("sc", StandardScaler()), ("r", Ridge(alpha=15.0))])
    ridge_ts.fit(tr[fourier_cols], tr["revenue_gbp"])
    ridge_pred = ridge_ts.predict(te[fourier_cols])

    lgb_ts_cols = ["t", "woy", "sin_1", "cos_1", "sin_2", "cos_2", "lag_1", "lag_2", "lag_4", "roll_4", "is_q4_peak"]
    lgb_ts = lgb.LGBMRegressor(
        n_estimators=160, learning_rate=0.04, num_leaves=10, min_child_samples=8,
        reg_lambda=5.0, random_state=42, verbose=-1,
    )
    lgb_ts.fit(tr[lgb_ts_cols], tr["revenue_gbp"])
    lgb_pred = lgb_ts.predict(te[lgb_ts_cols])

    ts_models = {}
    for mname, preds in [
        ("Naive Last-Week", naive_pred),
        ("4-Week Rolling Avg", roll4_pred),
        ("Ridge Fourier + Lags", ridge_pred),
        ("LightGBM Lag Forecaster", lgb_pred),
    ]:
        ts_models[mname] = {
            "mae_gbp": round(float(mean_absolute_error(y_te, preds)), 2),
            "rmse_gbp": round(float(np.sqrt(mean_squared_error(y_te, preds))), 2),
            "mape_pct": round(mape(y_te, preds), 2),
        }

    # Select best model on holdout and build 8-week forward recursive forecast
    best_ts = min(["Ridge Fourier + Lags", "LightGBM Lag Forecaster"], key=lambda k: ts_models[k]["mape_pct"])
    resid_std = float(np.std(y_te - (ridge_pred if best_ts == "Ridge Fourier + Lags" else lgb_pred)))

    # Retrain winning Fourier Ridge on full series for clean smooth 8-week forward projection
    ridge_full = Pipeline([("sc", StandardScaler()), ("r", Ridge(alpha=15.0))])
    ridge_full.fit(w_mod[fourier_cols], w_mod["revenue_gbp"])

    hist_out = w_mod[["order_week", "week_start_date", "revenue_gbp"]].copy()
    hist_out["actual_rev_gbp"] = hist_out["revenue_gbp"]
    hist_out["forecast_rev_gbp"] = np.nan
    hist_out.loc[hist_out.index[-holdout:], "forecast_rev_gbp"] = np.round(
        ridge_pred if best_ts == "Ridge Fourier + Lags" else lgb_pred, 2
    )
    hist_out["lower_80_gbp"] = np.where(hist_out["forecast_rev_gbp"].notna(), np.maximum(0, hist_out["forecast_rev_gbp"] - 1.28 * resid_std), np.nan)
    hist_out["upper_80_gbp"] = np.where(hist_out["forecast_rev_gbp"].notna(), hist_out["forecast_rev_gbp"] + 1.28 * resid_std, np.nan)
    hist_out["period_type"] = np.where(hist_out.index >= len(hist_out) - holdout, "Holdout Backtest", "History")

    # 8-week forward projection
    last_dt = pd.to_datetime(w_mod["week_start_date"].iloc[-1])
    last_t = float(w_mod["t"].iloc[-1])
    recent_vals = list(w_mod["revenue_gbp"].tail(4).values)
    fwd_rows = []
    for step in range(1, 9):
        nxt_dt = last_dt + pd.Timedelta(days=7 * step)
        woy = int(nxt_dt.isocalendar().week)
        row_x = pd.DataFrame([{
            "t": last_t + step,
            "sin_1": np.sin(2 * np.pi * woy / 52.18), "cos_1": np.cos(2 * np.pi * woy / 52.18),
            "sin_2": np.sin(4 * np.pi * woy / 52.18), "cos_2": np.cos(4 * np.pi * woy / 52.18),
            "sin_3": np.sin(6 * np.pi * woy / 52.18), "cos_3": np.cos(6 * np.pi * woy / 52.18),
            "lag_1": recent_vals[-1],
            "roll_4": float(np.mean(recent_vals[-4:])),
            "is_q4_peak": int(woy >= 44),
        }])
        pred_v = float(max(50000.0, ridge_full.predict(row_x)[0]))
        recent_vals.append(pred_v)
        band = 1.28 * resid_std * np.sqrt(1 + 0.12 * step)
        fwd_rows.append({
            "order_week": nxt_dt.strftime("%Y-W%W"),
            "week_start_date": nxt_dt.strftime("%Y-%m-%d"),
            "actual_rev_gbp": np.nan,
            "forecast_rev_gbp": round(pred_v, 2),
            "lower_80_gbp": round(max(0.0, pred_v - band), 2),
            "upper_80_gbp": round(pred_v + band, 2),
            "period_type": "Forward 8W Forecast",
        })

    fc_df = pd.concat(
        [hist_out[["order_week", "week_start_date", "actual_rev_gbp", "forecast_rev_gbp", "lower_80_gbp", "upper_80_gbp", "period_type"]], pd.DataFrame(fwd_rows)],
        ignore_index=True,
    )
    fc_df.to_csv(OUT_DIR / "weekly_revenue_forecast.csv", index=False)

    ts_summary = {
        "complete_weeks_modeled": int(len(w_mod)),
        "holdout_weeks": holdout,
        "selected_model": best_ts,
        "models": ts_models,
        "forward_8w_total_gbp": round(float(sum(r["forecast_rev_gbp"] for r in fwd_rows)), 2),
    }
    return ts_summary, fc_df


# ============================================================================
# 7. RENDER 8 PUBLICATION-GRADE TRUE AMOLED (#000000) VISUALIZATIONS
# ============================================================================
def render_all_8_visuals(
    qa: dict,
    star_tables: dict[str, pd.DataFrame],
    clv_payload: dict,
    viz_bundle: dict,
    ret_12: pd.DataFrame,
    surv_viz: dict,
    df_anom: pd.DataFrame,
    pairs_df: pd.DataFrame,
    fc_df: pd.DataFrame,
    ts_summary: dict,
) -> None:
    print("  Rendering 8 publication-grade True AMOLED (#000000) Data Science visuals...")

    # ---- FIG 1: 1.067M-Row Data QA Funnel & Multi-Sheet Revenue Waterfall ----
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.4), dpi=160)
    fig.patch.set_facecolor(BG)
    fig.suptitle("1.067M-Row Multi-Sheet Excel QA Audit & Revenue Concentration", color=TEXT, fontsize=14, fontweight="bold", y=0.97)

    stages = [
        "Total Raw Rows\n(2 Excel Sheets)",
        "Non-Canceled\nTransactions",
        "Identified\nCustomer ID",
        "Valid Product\n& Price > 0",
        "Clean Deduped\nSales Fact",
    ]
    vals_k = [
        qa["total_raw_rows"] / 1e3,
        (qa["total_raw_rows"] - qa["canceled_rows"]) / 1e3,
        (qa["total_raw_rows"] - qa["canceled_rows"] - qa["missing_customer_id_rows"]) / 1e3,
        (qa["clean_identified_sales_rows"] + qa["exact_clean_duplicates_removed"]) / 1e3,
        qa["clean_identified_sales_rows"] / 1e3,
    ]
    cols1 = [CYAN, VIOLET, AMBER, "#38BDF8", EMERALD]
    bars = ax1.barh(stages[::-1], vals_k[::-1], color=cols1[::-1], height=0.56)
    for b, v in zip(bars, vals_k[::-1]):
        ax1.text(v + 16, b.get_y() + b.get_height() / 2, f"{v:,.1f}K", va="center", color=TEXT, fontsize=9, fontweight="bold")
    ax1.set_xlim(0, max(vals_k) * 1.18)
    ax1.set_xlabel("Transactions (Thousands)")
    ax1.set_title("Multi-Sheet Data Hygiene Funnel", color=CYAN, fontweight="bold")
    ax1.grid(axis="x", ls=":", alpha=0.45)

    m_df = star_tables["v_monthly_executive_kpis"]
    ax2.bar(range(len(m_df)), m_df["revenue_gbp"] / 1e6, color=CYAN, alpha=0.72, label="Monthly Rev (£M)")
    ax2.plot(range(len(m_df)), m_df["rev_3m_rolling_avg"] / 1e6, color=EMERALD, lw=2.4, marker="o", ms=3.5, label="3M Rolling Avg")
    ax2.set_xticks(range(0, len(m_df), 3))
    ax2.set_xticklabels(m_df["order_month"].iloc[::3], rotation=35, ha="right", fontsize=8)
    ax2.set_ylabel("Clean Revenue (£ Millions)")
    ax2.set_title(f"25-Month Clean Revenue Trajectory (£{qa['clean_gross_revenue_gbp']/1e6:.2f}M Total)", color=EMERALD, fontweight="bold")
    ax2.grid(axis="y", ls=":", alpha=0.45)
    ax2.legend(frameon=False, fontsize=8.5)
    plt.tight_layout(rect=[0, 0.02, 1, 0.91])
    fig.savefig(FIG_DIR / "01_million_row_qa_funnel.png", facecolor=BG)
    plt.close(fig)

    # ---- FIG 2: Cohort Retention Heatmap + Exact Kaplan-Meier Survival Curves ----
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.6), dpi=160, gridspec_kw={"width_ratios": [1.15, 1.0]})
    fig.patch.set_facecolor(BG)
    fig.suptitle("Customer Lifecycle Intelligence — Cohort Retention & Kaplan-Meier Survival", color=TEXT, fontsize=14, fontweight="bold", y=0.97)

    hm = ret_12.iloc[:, 1:].values  # Months 1..12
    im = ax1.imshow(hm, cmap="viridis", aspect="auto", vmin=5, vmax=55)
    ax1.set_yticks(range(len(ret_12)))
    ax1.set_yticklabels(ret_12.index, fontsize=7.8, color=TEXT)
    ax1.set_xticks(range(hm.shape[1]))
    ax1.set_xticklabels([f"M+{c}" for c in ret_12.columns[1:]], fontsize=8, color=TEXT)
    for r_i in range(hm.shape[0]):
        for c_i in range(hm.shape[1]):
            if not np.isnan(hm[r_i, c_i]):
                ax1.text(c_i, r_i, f"{hm[r_i, c_i]:.0f}%", ha="center", va="center", color="#FFFFFF", fontsize=6.8, fontweight="bold")
    ax1.set_title("Monthly Cohort Retention Heatmap (M+1 to M+12)", color=CYAN, fontweight="bold")

    tier_cols = {"Loyal (5+ Orders)": EMERALD, "Repeat (2-4 Orders)": CYAN, "One-Time (1 Order)": ROSE}
    for tname, curve in surv_viz["km_curves"].items():
        xs = [p["month"] for p in curve]
        ys = [p["survival_pct"] for p in curve]
        ax2.step(xs, ys, where="post", lw=2.6, color=tier_cols[tname], label=f"{tname} (M12: {ys[12]:.1f}%)")
    ax2.set_xlabel("Customer Active Lifespan (Months)")
    ax2.set_ylabel("Kaplan-Meier Survival Probability S(t) %")
    ax2.set_title("Exact Right-Censored Survival Curves by Loyalty Tier", color=EMERALD, fontweight="bold")
    ax2.set_ylim(0, 105)
    ax2.grid(ls=":", alpha=0.45)
    ax2.legend(frameon=False, fontsize=8.5, loc="lower left")
    plt.tight_layout(rect=[0, 0.02, 1, 0.91])
    fig.savefig(FIG_DIR / "02_cohort_survival_kaplan_meier.png", facecolor=BG)
    plt.close(fig)

    # ---- FIG 3: Stage A 5-Model ROC-AUC Benchmark + Probability Calibration ----
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.4), dpi=160)
    fig.patch.set_facecolor(BG)
    fig.suptitle("Stage A: Out-of-Time 90-Day Repeat-Purchase Benchmark & Calibration", color=TEXT, fontsize=14, fontweight="bold", y=0.97)

    cls_m = clv_payload["stage_a_classification"]
    m_names = [k for k in cls_m.keys() if k != "Naive Baseline"]
    aucs = [cls_m[k]["test_roc_auc"] for k in m_names]
    errs_lo = [cls_m[k]["test_roc_auc"] - cls_m[k]["test_roc_auc_ci95"][0] for k in m_names]
    errs_hi = [cls_m[k]["test_roc_auc_ci95"][1] - cls_m[k]["test_roc_auc"] for k in m_names]
    bar_cols = [EMERALD if k == clv_payload["selected_classifier"] else CYAN for k in m_names]
    y_pos = np.arange(len(m_names))
    ax1.barh(y_pos, aucs, xerr=[errs_lo, errs_hi], color=bar_cols, height=0.54, capsize=4, error_kw=dict(ecolor=TEXT, lw=1.2))
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(m_names, color=TEXT, fontsize=9.2)
    for i, v in enumerate(aucs):
        ax1.text(v + errs_hi[i] + 0.004, i, f"{v:.4f}", va="center", color=TEXT, fontsize=8.8, fontweight="bold")
    ax1.set_xlim(0.70, 0.875)
    ax1.set_xlabel("Held-Out Out-of-Time Test ROC-AUC (95% Bootstrap CI)")
    ax1.set_title(f"Selected on Val AUC: {clv_payload['selected_classifier']}", color=EMERALD, fontweight="bold")
    ax1.grid(axis="x", ls=":", alpha=0.45)

    ax2.plot([0, 1], [0, 1], ls="--", color=MUTED, lw=1.3, label="Perfect Calibration")
    for mname, col in [("Logistic Regression", AMBER), ("LightGBM", CYAN), ("Stacking Ensemble", EMERALD)]:
        pt, pp = calibration_curve(viz_bundle["y_te_c"], viz_bundle["test_probs"][mname], n_bins=10, strategy="quantile")
        brier = cls_m[mname]["test_brier"]
        ax2.plot(pp, pt, marker="o", lw=2.2, color=col, label=f"{mname} (Brier {brier:.4f})")
    ax2.set_xlabel("Mean Predicted 90-Day Buy Probability")
    ax2.set_ylabel("Observed 90-Day Purchase Frequency")
    ax2.set_title("Reliability Calibration Curve (Held-Out Test)", color=CYAN, fontweight="bold")
    ax2.grid(ls=":", alpha=0.45)
    ax2.legend(frameon=False, fontsize=8.5)
    plt.tight_layout(rect=[0, 0.02, 1, 0.91])
    fig.savefig(FIG_DIR / "03_clv_classification_roc_calibration.png", facecolor=BG)
    plt.close(fig)

    # ---- FIG 4: Stage B Two-Stage 90-Day CLV Deciles & Cumulative Lorenz Capture ----
    dec = viz_bundle["deciles"].sort_values("clv_decile")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.4), dpi=160)
    fig.patch.set_facecolor(BG)
    fig.suptitle("Stage B: Two-Stage 90-Day CLV Decile Validation & Revenue Concentration", color=TEXT, fontsize=14, fontweight="bold", y=0.97)

    x_d = np.arange(len(dec))
    ax1.bar(x_d - 0.18, dec["avg_pred_clv"], width=0.35, color=CYAN, label="Predicted 90d CLV (£)")
    ax1.bar(x_d + 0.18, dec["avg_actual_spend"], width=0.35, color=EMERALD, label="Actual 90d Spend (£)")
    ax1.set_xticks(x_d)
    ax1.set_xticklabels([f"D{d}" for d in dec["clv_decile"]], fontsize=8.5)
    ax1.set_xlabel("Predicted CLV Decile (D10 = Top 10% Predicted VIPs)")
    ax1.set_ylabel("Average 90-Day Spend per Customer (£)")
    ax1.set_title("Predicted vs Actual 90-Day Spend Across Deciles", color=CYAN, fontweight="bold")
    ax1.grid(axis="y", ls=":", alpha=0.45)
    ax1.legend(frameon=False, fontsize=8.5)

    dec_desc = viz_bundle["deciles"].sort_values("clv_decile", ascending=False)
    cum_cust = np.arange(0, 110, 10)
    cum_rev = [0.0] + list(dec_desc["cum_rev_share_pct"].values)
    ax2.plot(cum_cust, cum_rev, marker="o", lw=2.6, color=EMERALD, label="Two-Stage ML CLV Gains Curve")
    ax2.plot([0, 100], [0, 100], ls="--", color=MUTED, lw=1.4, label="Random Targeting")
    ax2.fill_between(cum_cust, cum_cust, cum_rev, color=EMERALD, alpha=0.14)
    ax2.scatter([20], [cum_rev[2]], color=AMBER, s=90, zorder=6)
    ax2.annotate(
        f"Top 20% VIPs =\n{clv_payload['top20pct_predicted_actual_rev_capture_pct']:.1f}% of Actual Rev",
        (20, cum_rev[2]), xytext=(34, cum_rev[2] - 12), color=AMBER, fontsize=9, fontweight="bold",
        arrowprops=dict(arrowstyle="->", color=AMBER, lw=1.4),
    )
    ax2.set_xlabel("% of Customer Base Ranked by Predicted 90-Day CLV")
    ax2.set_ylabel("Cumulative % of Actual Next-90-Day Revenue")
    ax2.set_title("Cumulative Revenue Gains Curve (Held-Out Test)", color=EMERALD, fontweight="bold")
    ax2.grid(ls=":", alpha=0.45)
    ax2.legend(frameon=False, fontsize=8.5)
    plt.tight_layout(rect=[0, 0.02, 1, 0.91])
    fig.savefig(FIG_DIR / "04_clv_regression_decile_lift.png", facecolor=BG)
    plt.close(fig)

    # ---- FIG 5: SHAP Global Drivers + Local VIP vs Dormant Waterfall ----
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5), dpi=160)
    fig.patch.set_facecolor(BG)
    fig.suptitle("Explainable AI (TreeSHAP) — Global Drivers & Individual Customer Waterfall", color=TEXT, fontsize=14, fontweight="bold", y=0.97)

    s_top = viz_bundle["shap_df"].head(12).iloc[::-1]
    s_cols = [EMERALD if d == "increases_buy_prob" else ROSE for d in s_top["direction"]]
    ax1.barh(s_top["feature"], s_top["mean_abs_shap"], color=s_cols, height=0.6)
    ax1.set_xlabel("Mean |SHAP Value| (Log-Odds Impact)")
    ax1.set_title("Top-12 Global Drivers (Green = Lifts Buy Prob · Rose = Lowers)", color=CYAN, fontweight="bold")
    ax1.grid(axis="x", ls=":", alpha=0.45)

    # Local SHAP contrast: highest-prob VIP vs lowest-prob dormant customer
    sv = viz_bundle["sv"]
    te_out = viz_bundle["te_out"]
    vip_idx = int(np.argmax(te_out["pred_buy_prob"].values))
    risk_idx = int(np.argmin(te_out["pred_buy_prob"].values))
    top6_f = viz_bundle["shap_df"].head(6)["feature"].tolist()
    f_idxs = [FEATURE_COLS.index(f) for f in top6_f]
    y_l = np.arange(len(top6_f))
    ax2.barh(y_l + 0.18, [sv[vip_idx, i] for i in f_idxs], height=0.34, color=EMERALD, label=f"Top VIP (P={te_out['pred_buy_prob'].iloc[vip_idx]:.2f})")
    ax2.barh(y_l - 0.18, [sv[risk_idx, i] for i in f_idxs], height=0.34, color=ROSE, label=f"Dormant Risk (P={te_out['pred_buy_prob'].iloc[risk_idx]:.2f})")
    ax2.axvline(0, color=MUTED, lw=1.0)
    ax2.set_yticks(y_l)
    ax2.set_yticklabels(top6_f, color=TEXT, fontsize=8.8)
    ax2.set_xlabel("Local SHAP Contribution (Log-Odds)")
    ax2.set_title("Local SHAP Contrast: Top VIP vs High-Risk Dormant Buyer", color=VIOLET, fontweight="bold")
    ax2.grid(axis="x", ls=":", alpha=0.45)
    ax2.legend(frameon=False, fontsize=8.5)
    plt.tight_layout(rect=[0, 0.02, 1, 0.91])
    fig.savefig(FIG_DIR / "05_shap_clv_explainability.png", facecolor=BG)
    plt.close(fig)

    # ---- FIG 6: Isolation Forest Anomaly & Bulk-Return Detection Map ----
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.4), dpi=160)
    fig.patch.set_facecolor(BG)
    fig.suptitle("Unsupervised Anomaly Detection — Isolation Forest Wholesale & Bulk-Return Audit", color=TEXT, fontsize=14, fontweight="bold", y=0.97)

    norm = df_anom[df_anom["anomaly_flag"] == 0]
    anom = df_anom[df_anom["anomaly_flag"] == 1]
    ax1.scatter(norm["pca_1"], norm["pca_2"], s=14, color=CYAN, alpha=0.32, label=f"Normal Accounts (n={len(norm):,})")
    ax1.scatter(anom["pca_1"], anom["pca_2"], s=42, color=ROSE, edgecolors="#FFFFFF", lw=0.6, alpha=0.9, label=f"Flagged Anomalies (n={len(anom)})")
    ax1.set_xlabel("PCA 1 — Scale & Order Velocity")
    ax1.set_ylabel("PCA 2 — Cancellation & Return Intensity")
    ax1.set_title("2D PCA Behavioral Space (Isolation Forest Top 2%)", color=ROSE, fontweight="bold")
    ax1.grid(ls=":", alpha=0.45)
    ax1.legend(frameon=False, fontsize=8.5)

    ax2.scatter(np.log1p(norm["revenue_gbp"]), np.log1p(norm["canceled_gbp"]), s=14, color=VIOLET, alpha=0.35, label="Normal")
    ax2.scatter(np.log1p(anom["revenue_gbp"]), np.log1p(anom["canceled_gbp"]), s=44, color=AMBER, edgecolors=ROSE, lw=0.8, label="Flagged Anomaly")
    ax2.set_xlabel("log1p(Gross Revenue £)")
    ax2.set_ylabel("log1p(Canceled Value £)")
    ax2.set_title("Revenue vs Bulk-Cancellation Outlier Frontier", color=AMBER, fontweight="bold")
    ax2.grid(ls=":", alpha=0.45)
    ax2.legend(frameon=False, fontsize=8.5)
    plt.tight_layout(rect=[0, 0.02, 1, 0.91])
    fig.savefig(FIG_DIR / "06_isolation_forest_anomalies.png", facecolor=BG)
    plt.close(fig)

    # ---- FIG 7: Market Basket Lift & TruncatedSVD Latent SKU Bundles ----
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.5), dpi=160, gridspec_kw={"width_ratios": [1.25, 0.95]})
    fig.patch.set_facecolor(BG)
    fig.suptitle("SKU Intelligence — Market Basket Association Lift & TruncatedSVD Embeddings", color=TEXT, fontsize=14, fontweight="bold", y=0.97)

    top10_b = pairs_df.head(10).iloc[::-1]
    b_labels = [f"{r['product_a'][:20]} + {r['product_b'][:20]}" for _, r in top10_b.iterrows()]
    bars = ax1.barh(b_labels, top10_b["lift"], color=VIOLET, height=0.6)
    for b, (_, row) in zip(bars, top10_b.iterrows()):
        ax1.text(row["lift"] + 0.5, b.get_y() + b.get_height() / 2, f"{row['lift']:.1f}x (SVD {row['svd_cosine_pct']:.0f}%)", va="center", color=TEXT, fontsize=7.8, fontweight="bold")
    ax1.set_xlim(0, top10_b["lift"].max() * 1.28)
    ax1.set_xlabel("Association Lift Factor (x above random)")
    ax1.set_title("Top-10 Co-Purchase Bundles (Min 80 Co-Orders)", color=VIOLET, fontweight="bold")
    ax1.tick_params(axis="y", labelsize=7.8)
    ax1.grid(axis="x", ls=":", alpha=0.45)

    abc_df = star_tables["v_product_abc_pareto"]
    abc_grp = abc_df.groupby("abc_class", as_index=False).agg(skus=("stock_code", "count"), rev=("revenue_gbp", "sum"))
    abc_grp["rev_pct"] = abc_grp["rev"] / abc_grp["rev"].sum() * 100
    abc_grp["sku_pct"] = abc_grp["skus"] / abc_grp["skus"].sum() * 100
    x_a = np.arange(len(abc_grp))
    ax2.bar(x_a - 0.18, abc_grp["sku_pct"], width=0.35, color=CYAN, label="% of SKUs")
    ax2.bar(x_a + 0.18, abc_grp["rev_pct"], width=0.35, color=EMERALD, label="% of Revenue")
    ax2.set_xticks(x_a)
    ax2.set_xticklabels(abc_grp["abc_class"], fontsize=8.4)
    ax2.set_ylabel("Share (%)")
    ax2.set_title(f"SKU ABC Pareto Across {len(abc_df):,} Products", color=EMERALD, fontweight="bold")
    ax2.grid(axis="y", ls=":", alpha=0.45)
    ax2.legend(frameon=False, fontsize=8.5)
    plt.tight_layout(rect=[0, 0.02, 1, 0.91])
    fig.savefig(FIG_DIR / "07_svd_market_basket_network.png", facecolor=BG)
    plt.close(fig)

    # ---- FIG 8: Weekly Revenue Time-Series Forecast (12W Holdout + 8W Forward) ----
    fig, ax = plt.subplots(figsize=(13.5, 5.4), dpi=160)
    fig.patch.set_facecolor(BG)
    xs = np.arange(len(fc_df))
    ax.plot(xs, fc_df["actual_rev_gbp"] / 1e3, color=CYAN, lw=2.2, label="Actual Weekly Revenue (£K)")
    fc_mask = fc_df["forecast_rev_gbp"].notna()
    ax.plot(xs[fc_mask], fc_df.loc[fc_mask, "forecast_rev_gbp"] / 1e3, color=EMERALD, lw=2.4, ls="--", marker="o", ms=3.5, label=f"{ts_summary['selected_model']} (Holdout + 8W Fwd)")
    ax.fill_between(
        xs[fc_mask],
        fc_df.loc[fc_mask, "lower_80_gbp"] / 1e3,
        fc_df.loc[fc_mask, "upper_80_gbp"] / 1e3,
        color=EMERALD, alpha=0.18, label="80% Empirical Prediction Band",
    )
    split_idx = int((fc_df["period_type"] == "History").sum())
    ax.axvline(split_idx - 0.5, color=AMBER, ls=":", lw=1.6, label="12-Week Unseen Holdout Split")
    ax.set_xticks(xs[::8])
    ax.set_xticklabels(fc_df["week_start_date"].iloc[::8], rotation=30, ha="right", fontsize=8.2)
    ax.set_ylabel("Weekly Revenue (£ Thousands)")
    best_mape = ts_summary["models"][ts_summary["selected_model"]]["mape_pct"]
    naive_mape = ts_summary["models"]["Naive Last-Week"]["mape_pct"]
    ax.set_title(
        f"Multi-Year Weekly Revenue Forecast — {ts_summary['selected_model']} ({best_mape:.2f}% MAPE vs Naive {naive_mape:.2f}%)",
        color=TEXT, fontsize=13.5, fontweight="bold", pad=12,
    )
    ax.grid(ls=":", alpha=0.45)
    ax.legend(frameon=False, fontsize=8.8, loc="upper left")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "08_weekly_revenue_timeseries_forecast.png", facecolor=BG)
    plt.close(fig)


def main() -> None:
    clean_sales, invoices, qa, star_tables = build_warehouse()
    clv_payload, _, viz_bundle = run_two_stage_clv(invoices, clean_sales, star_tables["raw_cancels"])
    surv_summary, ret_12, surv_viz = run_survival_and_cohorts(invoices)
    anom_summary, df_anom = run_anomaly_detection(invoices, star_tables["cancels_total"])
    basket_summary, pairs_df = run_basket_and_svd(clean_sales)
    ts_summary, fc_df = run_weekly_forecast(star_tables["v_weekly_revenue_series"])

    render_all_8_visuals(
        qa, star_tables, clv_payload, viz_bundle, ret_12, surv_viz, df_anom, pairs_df, fc_df, ts_summary
    )

    # Save cohort retention matrix CSV for Excel & Dashboard
    ret_12.to_csv(OUT_DIR / "cohort_retention_matrix.csv")

    abc_df = star_tables["v_product_abc_pareto"]
    abc_counts = abc_df.groupby("abc_class").agg(skus=("stock_code", "count"), revenue_gbp=("revenue_gbp", "sum")).to_dict(orient="index")

    metrics = {
        "dataset": "Official UCI Online Retail II Multi-Sheet Excel (1,067,371 Real UK E-Commerce Transactions, 2009-2011)",
        "qa_audit": {k: (int(v) if isinstance(v, (np.integer, int)) else round(float(v), 2)) for k, v in qa.items()},
        "clv_engine": clv_payload,
        "survival_and_cohorts": surv_summary,
        "anomaly_detection": anom_summary,
        "market_basket_svd": basket_summary,
        "weekly_forecast": ts_summary,
        "abc_pareto": abc_counts,
        "top5_countries": star_tables["v_country_performance"].head(5).to_dict(orient="records"),
    }
    (OUT_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    print("ALL 1M-ROW DATA SCIENCE PIPELINE STAGES COMPLETE -> outputs/metrics.json + 8 AMOLED visuals!")


if __name__ == "__main__":
    main()
