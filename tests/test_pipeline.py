"""Automated QA test suite for the 1M+ Row UK Retail Multi-Model Data Science Engine."""

import json
import sqlite3
from pathlib import Path
import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "outputs"
DB_PATH = OUT_DIR / "retail_1m_dw.db"
METRICS_PATH = OUT_DIR / "metrics.json"
XLSX_PATH = OUT_DIR / "Retail_1M_DataScience_Executive_Workbook.xlsx"


def test_metrics_and_million_row_integrity() -> None:
    assert METRICS_PATH.exists(), "metrics.json missing!"
    m = json.loads(METRICS_PATH.read_text(encoding="utf-8"))

    qa = m["qa_audit"]
    assert qa["total_raw_rows"] >= 1_000_000, f"Expected >1M raw rows, got {qa['total_raw_rows']}"
    assert qa["sheet_2009_2010_rows"] > 500_000
    assert qa["sheet_2010_2011_rows"] > 500_000
    assert qa["clean_identified_sales_rows"] > 700_000
    assert qa["distinct_customers"] > 5_000
    assert qa["clean_gross_revenue_gbp"] > 15_000_000

    clv = m["clv_engine"]
    best_c = clv["selected_classifier"]
    assert clv["stage_a_classification"][best_c]["test_roc_auc"] >= 0.76
    assert clv["stage_a_classification"][best_c]["test_brier"] <= 0.22
    assert clv["top20pct_predicted_actual_rev_capture_pct"] >= 60.0
    assert len(clv["top_shap_features"]) == 12

    surv = m["survival_and_cohorts"]
    assert surv["repeat_customer_rate_pct"] > 50.0

    anom = m["anomaly_detection"]
    assert anom["anomalies_flagged"] >= 50

    bsk = m["market_basket_svd"]
    assert bsk["high_lift_bundles_found"] >= 20
    assert bsk["max_bundle_lift"] >= 5.0

    ts = m["weekly_forecast"]
    best_ts = ts["selected_model"]
    assert ts["models"][best_ts]["mape_pct"] < 25.0


def test_sql_zero_fanout_when_db_present() -> None:
    if DB_PATH.exists():
        conn = sqlite3.connect(DB_PATH)
        tot, uniq = conn.execute("SELECT COUNT(*), COUNT(DISTINCT invoice) FROM fact_invoices_agg").fetchone()
        conn.close()
        assert tot > 30_000
        assert tot == uniq, f"SQL FAN-OUT DETECTED! rows={tot} != distinct invoices={uniq}"
    else:
        # In lightweight CI without 45MB raw xlsx, validate exported star schema CSVs exist & sum cleanly
        m_df = pd.read_csv(OUT_DIR / "star_schema" / "v_monthly_executive_kpis.csv")
        assert len(m_df) >= 24
        assert m_df["revenue_gbp"].sum() > 15_000_000


def test_8_sheet_excel_workbook_formulas_and_charts() -> None:
    assert XLSX_PATH.exists(), "8-sheet Excel workbook missing!"
    wb = openpyxl.load_workbook(XLSX_PATH, data_only=False)
    expected_sheets = {
        "Executive_Dashboard",
        "Monthly_KPIs_SQL",
        "Country_Scorecard",
        "SKU_ABC_Pareto",
        "What_If_CLV_Simulator",
        "CLV_VIP_Predictions",
        "Anomaly_&_Basket_Lab",
        "Weekly_Forecast_&_Cohorts",
    }
    assert expected_sheets.issubset(set(wb.sheetnames)), f"Missing sheets: {expected_sheets - set(wb.sheetnames)}"

    total_formulas = sum(
        1
        for ws in wb.worksheets
        for row in ws.iter_rows(values_only=True)
        for v in row
        if isinstance(v, str) and v.startswith("=")
    )
    assert total_formulas >= 100, f"Expected >=100 live Excel formulas across workbook, got {total_formulas}"
    assert len(wb["Executive_Dashboard"]._charts) >= 1
    assert len(wb["Monthly_KPIs_SQL"]._charts) >= 1
    assert len(wb["SKU_ABC_Pareto"]._charts) >= 1
    assert len(wb["Weekly_Forecast_&_Cohorts"]._charts) >= 1


def test_all_8_amoled_visuals_and_csvs() -> None:
    figs = [
        "01_million_row_qa_funnel.png",
        "02_cohort_survival_kaplan_meier.png",
        "03_clv_classification_roc_calibration.png",
        "04_clv_regression_decile_lift.png",
        "05_shap_clv_explainability.png",
        "06_isolation_forest_anomalies.png",
        "07_svd_market_basket_network.png",
        "08_weekly_revenue_timeseries_forecast.png",
    ]
    for f in figs:
        p = OUT_DIR / "figures" / f
        assert p.exists() and p.stat().st_size > 25_000, f"Missing/corrupt AMOLED visual: {f}"

    vip = pd.read_csv(OUT_DIR / "clv_vip_predictions_top500.csv")
    assert len(vip) == 500
    assert vip["pred_buy_prob"].between(0, 1).all()


if __name__ == "__main__":
    test_metrics_and_million_row_integrity()
    test_sql_zero_fanout_when_db_present()
    test_8_sheet_excel_workbook_formulas_and_charts()
    test_all_8_amoled_visuals_and_csvs()
    print("ALL 1M-ROW RETAIL DATA SCIENCE PIPELINE TESTS PASSED!")
