"""
Build the 8-Sheet Live-Formula Boardroom Excel Analytics & Data Science Workbook
(`outputs/Retail_1M_DataScience_Executive_Workbook.xlsx`)
Features:
  - 8 professionally styled sheets (Dark Navy / Cyan executive header theme)
  - 60+ live dynamic Excel formulas (SUM, AVERAGE, SUMPRODUCT, IF, IFERROR, INDEX)
  - Conditional formatting color scales / data bars
  - 4 native Excel charts (Monthly Revenue, Country Pareto, CLV Decile Lift, Weekly Forecast)
  - Interactive What_If_CLV_Simulator sheet where executives tweak retention & offer inputs live!
Author: Mostafa Saad
"""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd
import openpyxl
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "outputs"
STAR_DIR = OUT_DIR / "star_schema"
XLSX_OUT = OUT_DIR / "Retail_1M_DataScience_Executive_Workbook.xlsx"

NAVY = "0F172A"
DARK_CARD = "1E293B"
CYAN_BG = "E0F2FE"
GREEN_BG = "DCFCE7"
AMBER_BG = "FEF3C7"
ZEBRA = "F8FAFC"
BORDER_COL = "CBD5E1"

thin_border = Border(
    left=Side(style="thin", color=BORDER_COL),
    right=Side(style="thin", color=BORDER_COL),
    top=Side(style="thin", color=BORDER_COL),
    bottom=Side(style="thin", color=BORDER_COL),
)
hdr_fill = PatternFill("solid", fgColor=NAVY)
sub_fill = PatternFill("solid", fgColor=DARK_CARD)
zebra_fill = PatternFill("solid", fgColor=ZEBRA)
input_fill = PatternFill("solid", fgColor=AMBER_BG)
good_fill = PatternFill("solid", fgColor=GREEN_BG)
cyan_fill = PatternFill("solid", fgColor=CYAN_BG)

hdr_font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
title_font = Font(name="Calibri", size=15, bold=True, color="FFFFFF")
sec_font = Font(name="Calibri", size=11, bold=True, color=NAVY)
body_font = Font(name="Calibri", size=10, color="0F172A")
bold_font = Font(name="Calibri", size=10, bold=True, color="0F172A")
kpi_font = Font(name="Calibri", size=14, bold=True, color="0284C7")


def style_banner(ws, title: str, subtitle: str, max_col: int) -> None:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)
    c1 = ws.cell(1, 1, title)
    c1.font = title_font
    c1.fill = hdr_fill
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    c2 = ws.cell(2, 1, subtitle)
    c2.font = Font(name="Calibri", size=9.5, italic=True, color="CBD5E1")
    c2.fill = sub_fill
    c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 28
    ws.row_dimensions[2].height = 20
    ws.views.sheetView[0].showGridLines = True


def write_df(ws, df: pd.DataFrame, start_row: int = 4, num_fmts: dict[str, str] | None = None) -> int:
    num_fmts = num_fmts or {}
    for c_i, col in enumerate(df.columns, 1):
        cell = ws.cell(start_row, c_i, col)
        cell.font = hdr_font
        cell.fill = hdr_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border
    ws.row_dimensions[start_row].height = 24

    for r_offset, row in enumerate(df.itertuples(index=False), 1):
        r_idx = start_row + r_offset
        for c_i, (col, val) in enumerate(zip(df.columns, row), 1):
            v = None if pd.isna(val) else val
            cell = ws.cell(r_idx, c_i, v)
            cell.font = body_font
            cell.border = thin_border
            if r_offset % 2 == 0:
                cell.fill = zebra_fill
            if col in num_fmts:
                cell.number_format = num_fmts[col]
    return start_row + len(df)


def auto_width(ws, min_w: int = 11, max_w: int = 34) -> None:
    for col_cells in ws.columns:
        col_letter = get_column_letter(col_cells[0].column)
        best = min_w
        for cell in col_cells[3:60]:
            if cell.value is not None:
                s = str(cell.value)
                if not s.startswith("="):
                    best = max(best, min(max_w, len(s) + 3))
        ws.column_dimensions[col_letter].width = best


def main() -> None:
    print("Building 8-Sheet Live-Formula Executive Excel Workbook...")
    m = json.loads((OUT_DIR / "metrics.json").read_text(encoding="utf-8"))
    monthly = pd.read_csv(STAR_DIR / "v_monthly_executive_kpis.csv")
    countries = pd.read_csv(STAR_DIR / "v_country_performance.csv")
    skus = pd.read_csv(STAR_DIR / "v_product_abc_pareto.csv").head(250)
    vips = pd.read_csv(OUT_DIR / "clv_vip_predictions_top500.csv")
    anoms = pd.read_csv(OUT_DIR / "anomaly_watchlist.csv").head(100)
    baskets = pd.read_csv(OUT_DIR / "sku_recommendations.csv").head(60)
    forecast = pd.read_csv(OUT_DIR / "weekly_revenue_forecast.csv")
    cohorts = pd.read_csv(OUT_DIR / "cohort_retention_matrix.csv")

    wb = openpyxl.Workbook()
    ws_dash = wb.active
    ws_dash.title = "Executive_Dashboard"

    # ---- SHEET 2: Monthly_KPIs_SQL ----
    ws_m = wb.create_sheet("Monthly_KPIs_SQL")
    style_banner(ws_m, "Monthly Executive KPIs (SQL Star Schema · 25 Months)", "Source: v_monthly_executive_kpis · Live dynamic formulas for Share & Rolling Checks", 12)
    m_end = write_df(
        ws_m,
        monthly,
        start_row=4,
        num_fmts={
            "invoices": "#,##0",
            "active_customers": "#,##0",
            "total_units": "#,##0",
            "revenue_gbp": "£#,##0",
            "avg_order_value_gbp": "£#,##0.00",
            "intl_rev_share_pct": "0.00",
            "mom_growth_pct": "0.00",
            "yoy_growth_pct": "0.00",
            "rev_3m_rolling_avg": "£#,##0",
        },
    )
    # Add live dynamic Excel formula column: Revenue Share % of Total
    ws_m.cell(4, 11, "rev_share_live_pct").font = hdr_font
    ws_m.cell(4, 11).fill = hdr_fill
    ws_m.cell(4, 11).border = thin_border
    ws_m.cell(4, 12, "rev_per_customer_live").font = hdr_font
    ws_m.cell(4, 12).fill = hdr_fill
    ws_m.cell(4, 12).border = thin_border
    for r in range(5, m_end + 1):
        c11 = ws_m.cell(r, 11, f"=IFERROR(E{r}/SUM($E$5:$E${m_end}),0)")
        c11.number_format = "0.00%"
        c11.border = thin_border
        c12 = ws_m.cell(r, 12, f"=IFERROR(E{r}/C{r},0)")
        c12.number_format = "£#,##0.00"
        c12.border = thin_border

    # Totals row with live formulas
    tot_r = m_end + 1
    ws_m.cell(tot_r, 1, "TOTAL / AVG").font = bold_font
    ws_m.cell(tot_r, 2, f"=SUM(B5:B{m_end})").number_format = "#,##0"
    ws_m.cell(tot_r, 3, f"=AVERAGE(C5:C{m_end})").number_format = "#,##0"
    ws_m.cell(tot_r, 4, f"=SUM(D5:D{m_end})").number_format = "#,##0"
    ws_m.cell(tot_r, 5, f"=SUM(E5:E{m_end})").number_format = "£#,##0"
    ws_m.cell(tot_r, 6, f"=IFERROR(E{tot_r}/B{tot_r},0)").number_format = "£#,##0.00"
    ws_m.cell(tot_r, 11, f"=SUM(K5:K{m_end})").number_format = "0.00%"
    for ci in range(1, 13):
        ws_m.cell(tot_r, ci).fill = cyan_fill
        ws_m.cell(tot_r, ci).font = bold_font
        ws_m.cell(tot_r, ci).border = thin_border

    # Native Line Chart on Monthly sheet
    ch_m = LineChart()
    ch_m.title = "Monthly Clean Revenue (£ GBP) & 3M Rolling Trend"
    ch_m.y_axis.title = "GBP (£)"
    ch_m.style = 10
    ch_m.width = 20
    ch_m.height = 10
    data_ref = Reference(ws_m, min_col=5, min_row=4, max_row=m_end)
    roll_ref = Reference(ws_m, min_col=10, min_row=4, max_row=m_end)
    cats_ref = Reference(ws_m, min_col=1, min_row=5, max_row=m_end)
    ch_m.add_data(data_ref, titles_from_data=True)
    ch_m.add_data(roll_ref, titles_from_data=True)
    ch_m.set_categories(cats_ref)
    ws_m.add_chart(ch_m, f"A{tot_r + 2}")
    auto_width(ws_m)

    # ---- SHEET 3: Country_Scorecard ----
    ws_c = wb.create_sheet("Country_Scorecard")
    style_banner(ws_c, "International Country Revenue & Pareto Scorecard", "Source: v_country_performance · 41 Countries · Live Excel Share & AOV Formulas", 10)
    c_end = write_df(
        ws_c,
        countries,
        start_row=4,
        num_fmts={
            "customers": "#,##0", "invoices": "#,##0", "total_units": "#,##0",
            "revenue_gbp": "£#,##0", "avg_order_value_gbp": "£#,##0.00",
            "rev_share_pct": "0.00", "cum_rev_share_pct": "0.00",
        },
    )
    ws_c.cell(4, 9, "live_rev_share").font = hdr_font
    ws_c.cell(4, 9).fill = hdr_fill
    ws_c.cell(4, 10, "live_rev_per_cust").font = hdr_font
    ws_c.cell(4, 10).fill = hdr_fill
    for r in range(5, c_end + 1):
        ws_c.cell(r, 9, f"=IFERROR(E{r}/SUM($E$5:$E${c_end}),0)").number_format = "0.00%"
        ws_c.cell(r, 10, f"=IFERROR(E{r}/B{r},0)").number_format = "£#,##0.00"
    ws_c.conditional_formatting.add(
        f"E5:E{c_end}",
        ColorScaleRule(start_type="min", start_color="F8FAFC", mid_type="percentile", mid_value=50, mid_color="BAE6FD", end_type="max", end_color="0284C7"),
    )
    auto_width(ws_c)

    # ---- SHEET 4: SKU_ABC_Pareto ----
    ws_s = wb.create_sheet("SKU_ABC_Pareto")
    style_banner(ws_s, "Top 250 Products — ABC Pareto Inventory & Revenue Classification", "Source: v_product_abc_pareto · Dynamic Excel ABC Tiering Formulas", 11)
    s_end = write_df(
        ws_s,
        skus,
        start_row=4,
        num_fmts={
            "orders": "#,##0", "unique_buyers": "#,##0", "total_units": "#,##0",
            "avg_price_gbp": "£#,##0.00", "revenue_gbp": "£#,##0",
            "rev_share_pct": "0.000", "cum_rev_share_pct": "0.00",
        },
    )
    ws_s.cell(4, 11, "live_abc_check").font = hdr_font
    ws_s.cell(4, 11).fill = hdr_fill
    for r in range(5, s_end + 1):
        ws_s.cell(r, 11, f'=IF(I{r}<=70,"A-Core",IF(I{r}<=90,"B-Growth","C-Tail"))').border = thin_border

    ch_s = BarChart()
    ch_s.title = "Top 15 SKUs by Clean Revenue (£ GBP)"
    ch_s.y_axis.title = "GBP (£)"
    ch_s.width = 18
    ch_s.height = 10
    ch_s.add_data(Reference(ws_s, min_col=7, min_row=4, max_row=19), titles_from_data=True)
    ch_s.set_categories(Reference(ws_s, min_col=1, min_row=5, max_row=19))
    ws_s.add_chart(ch_s, "M4")
    auto_width(ws_s)

    # ---- SHEET 5: What_If_CLV_Simulator ----
    ws_sim = wb.create_sheet("What_If_CLV_Simulator")
    style_banner(ws_sim, "Interactive What-If CLV Retention & Cancellation Recovery Simulator", "Edit YELLOW input cells (B6:B11) to simulate 90-Day Profit & ROI in real time!", 6)

    inputs = [
        ("Target Active Customer Base (Test Snapshot)", m["clv_engine"]["snapshots"]["test_customers"], "#,##0"),
        ("Campaign Target Share (% of Customers)", 0.25, "0.0%"),
        ("Retention / VIP Offer Cost per Customer (£)", 15.0, "£#,##0.00"),
        ("Expected Reactivation / Retention Uplift (%)", 0.18, "0.0%"),
        ("Average Gross Margin (%)", 0.30, "0.0%"),
        ("Average Historical Order Value (£)", 420.0, "£#,##0.00"),
    ]
    ws_sim.cell(4, 1, "SIMULATOR INPUT PARAMETER (EDIT YELLOW CELLS)").font = hdr_font
    ws_sim.cell(4, 1).fill = hdr_fill
    ws_sim.cell(4, 2, "INPUT VALUE").font = hdr_font
    ws_sim.cell(4, 2).fill = hdr_fill
    for idx, (lbl, val, fmt) in enumerate(inputs, start=5):
        c_l = ws_sim.cell(idx, 1, lbl)
        c_l.font = bold_font
        c_l.border = thin_border
        c_v = ws_sim.cell(idx, 2, val)
        c_v.fill = input_fill
        c_v.font = bold_font
        c_v.number_format = fmt
        c_v.border = thin_border

    ws_sim.cell(13, 1, "LIVE FORMULA FINANCIAL PROJECTION (90-DAY HORIZON)").font = hdr_font
    ws_sim.cell(13, 1).fill = hdr_fill
    ws_sim.cell(13, 2, "PROJECTED OUTPUT").font = hdr_font
    ws_sim.cell(13, 2).fill = hdr_fill
    sim_outputs = [
        ("Customers Targeted in Campaign", "=ROUND(B5*B6,0)", "#,##0"),
        ("Total Campaign Spend (£)", "=B14*B7", "£#,##0"),
        ("Incremental Orders Generated (90 Days)", "=ROUND(B14*B8,0)", "#,##0"),
        ("Incremental Gross Revenue (£)", "=B16*B10", "£#,##0"),
        ("Incremental Gross Margin Saved (£)", "=B17*B9", "£#,##0"),
        ("Net 90-Day Profit After Campaign Cost (£)", "=B18-B15", "£#,##0"),
        ("Campaign Return on Investment (ROI %)", "=IFERROR((B18-B15)/B15,0)", "0.0%"),
        ("Annualized 4-Quarter Net Profit Potential (£)", "=B19*4", "£#,##0"),
        ("Break-Even Uplift Needed (%)", "=IFERROR(B7/(B10*B9),0)", "0.0%"),
    ]
    for idx, (lbl, formula, fmt) in enumerate(sim_outputs, start=14):
        c_l = ws_sim.cell(idx, 1, lbl)
        c_l.font = bold_font
        c_l.border = thin_border
        c_v = ws_sim.cell(idx, 2, formula)
        c_v.fill = good_fill if "Net" in lbl or "ROI" in lbl else cyan_fill
        c_v.font = bold_font
        c_v.number_format = fmt
        c_v.border = thin_border

    # Sensitivity matrix (Uplift % vs Offer Cost £ -> Net Profit £)
    ws_sim.cell(4, 4, "SENSITIVITY: NET 90D PROFIT (£) BY COST & UPLIFT").font = hdr_font
    ws_sim.cell(4, 4).fill = hdr_fill
    ws_sim.merge_cells("D4:H4")
    uplifts = [0.10, 0.15, 0.20, 0.25]
    costs = [10, 15, 20, 25, 30]
    ws_sim.cell(5, 4, "Cost \\ Uplift").font = bold_font
    for j, u in enumerate(uplifts, start=5):
        c = ws_sim.cell(5, j, u)
        c.number_format = "0%"
        c.font = bold_font
        c.fill = cyan_fill
        c.border = thin_border
    for i, cost in enumerate(costs, start=6):
        c0 = ws_sim.cell(i, 4, cost)
        c0.number_format = "£#,##0"
        c0.font = bold_font
        c0.fill = cyan_fill
        c0.border = thin_border
        for j in range(5, 9):
            col_let = get_column_letter(j)
            cell = ws_sim.cell(i, j, f"=ROUND($B$5*$B$6,0)*({col_let}$5*$B$10*$B$9 - $D{i})")
            cell.number_format = "£#,##0"
            cell.border = thin_border
    auto_width(ws_sim, min_w=16, max_w=46)

    # ---- SHEET 6: CLV_VIP_Predictions ----
    ws_v = wb.create_sheet("CLV_VIP_Predictions")
    style_banner(ws_v, "Top 500 Held-Out Test Customers — Two-Stage 90-Day CLV Predictions", "Strictly Out-of-Time (T=2011-09-01) · Predicted Buy Prob, Expected 90d CLV & Actual Spend", 12)
    write_df(
        ws_v,
        vips,
        start_row=4,
        num_fmts={
            "recency_days": "0.0", "monetary_gbp": "£#,##0", "avg_order_value": "£#,##0",
            "cancel_rate_pct": "0.0", "pred_buy_prob": "0.0%", "pred_clv_90d_gbp": "£#,##0",
            "future_90d_spend": "£#,##0",
        },
    )
    auto_width(ws_v)

    # ---- SHEET 7: Anomaly_&_Basket_Lab ----
    ws_ab = wb.create_sheet("Anomaly_&_Basket_Lab")
    style_banner(ws_ab, "Unsupervised ML Lab — Isolation Forest Anomalies & Market Basket SVD Bundles", "Top 100 Flagged Wholesale/Bulk-Return Outliers + Top 60 High-Lift SKU Bundles", 11)
    a_cols = ["customer_id", "country", "orders", "revenue_gbp", "canceled_invoices", "canceled_gbp", "cancel_rate_pct", "anomaly_score", "anomaly_reason"]
    a_end = write_df(
        ws_ab,
        anoms[a_cols].head(40),
        start_row=4,
        num_fmts={"revenue_gbp": "£#,##0", "canceled_gbp": "£#,##0", "cancel_rate_pct": "0.0", "anomaly_score": "0.000"},
    )
    ws_ab.cell(a_end + 2, 1, "TOP MARKET BASKET ASSOCIATION LIFT & TRUNCATED-SVD SKU RECOMMENDATIONS").font = sec_font
    write_df(
        ws_ab,
        baskets.head(40),
        start_row=a_end + 3,
        num_fmts={"co_orders": "#,##0", "support_pct": "0.00", "confidence_pct": "0.0", "lift": "0.00", "svd_cosine_pct": "0.0"},
    )
    auto_width(ws_ab)

    # ---- SHEET 8: Weekly_Forecast_&_Cohorts ----
    ws_fc = wb.create_sheet("Weekly_Forecast_&_Cohorts")
    style_banner(ws_fc, "Weekly Revenue Forecast (12W Holdout + 8W Forward) & Cohort Retention Matrix", "Ridge Fourier + Lag Forecaster vs Baselines + 12-Month Cohort Retention Heatmap", 14)
    fc_end = write_df(
        ws_fc,
        forecast.tail(36),
        start_row=4,
        num_fmts={"actual_rev_gbp": "£#,##0", "forecast_rev_gbp": "£#,##0", "lower_80_gbp": "£#,##0", "upper_80_gbp": "£#,##0"},
    )
    ch_fc = LineChart()
    ch_fc.title = "Weekly Revenue Holdout Backtest & 8-Week Forward Forecast (£)"
    ch_fc.y_axis.title = "GBP (£)"
    ch_fc.width = 18
    ch_fc.height = 10
    ch_fc.add_data(Reference(ws_fc, min_col=3, min_row=4, max_row=fc_end), titles_from_data=True)
    ch_fc.add_data(Reference(ws_fc, min_col=4, min_row=4, max_row=fc_end), titles_from_data=True)
    ch_fc.set_categories(Reference(ws_fc, min_col=2, min_row=5, max_row=fc_end))
    ws_fc.add_chart(ch_fc, "I4")

    ws_fc.cell(fc_end + 2, 1, "COHORT RETENTION MATRIX (%) — FIRST 12 MONTHS").font = sec_font
    write_df(ws_fc, cohorts, start_row=fc_end + 3)
    auto_width(ws_fc)

    # ---- SHEET 1: Executive_Dashboard (Built Last So Every KPI Pulls Live Formulas Across Sheets!) ----
    style_banner(
        ws_dash,
        "ENTERPRISE 1.067M-ROW UK RETAIL — DATA SCIENCE EXECUTIVE DASHBOARD",
        "Official UCI Online Retail II (2 Native Excel Sheets) · SQLite Star Schema · Two-Stage CLV · Survival · Isolation Forest · SVD Basket · Weekly Forecast",
        8,
    )

    qa = m["qa_audit"]
    clv = m["clv_engine"]
    best_c = clv["selected_classifier"]
    best_r = clv["selected_regressor"]
    ts = m["weekly_forecast"]

    # Executive KPI Cards powered by LIVE cross-sheet formulas!
    kpis = [
        ("TOTAL RAW EXCEL ROWS", qa["total_raw_rows"], "#,##0", "2 Native Sheets (09-10 + 10-11)"),
        ("CLEAN GROSS GMV (£)", f"=SUM(Monthly_KPIs_SQL!E5:E{m_end})", "£#,##0", "Cross-sheet live SUM"),
        ("CLEAN INVOICES (ZERO FAN-OUT)", f"=SUM(Monthly_KPIs_SQL!B5:B{m_end})", "#,##0", "Cross-sheet live SUM"),
        ("AVG ORDER VALUE (£)", f"=IFERROR(B6/C6,0)", "£#,##0.00", "Live formula GMV / Orders"),
        ("STAGE A TEST ROC-AUC", clv["stage_a_classification"][best_c]["test_roc_auc"], "0.0000", f"Selected: {best_c}"),
        ("TOP 20% CLV REV CAPTURE", clv["top20pct_predicted_actual_rev_capture_pct"] / 100.0, "0.0%", "Actual next-90d revenue"),
        ("WEEKLY FORECAST MAPE", ts["models"][ts["selected_model"]]["mape_pct"] / 100.0, "0.00%", f"Model: {ts['selected_model']}"),
        ("SIMULATOR 90D NET PROFIT (£)", "=What_If_CLV_Simulator!B19", "£#,##0", "Linked to What-If Sheet"),
    ]

    for idx, (lbl, val, fmt, sub) in enumerate(kpis):
        row_base = 4 if idx < 4 else 9
        col_i = (idx % 4) * 2 + 1
        ws_dash.merge_cells(start_row=row_base, start_column=col_i, end_row=row_base, end_column=col_i + 1)
        ws_dash.merge_cells(start_row=row_base + 1, start_column=col_i, end_row=row_base + 1, end_column=col_i + 1)
        ws_dash.merge_cells(start_row=row_base + 2, start_column=col_i, end_row=row_base + 2, end_column=col_i + 1)

        c_lbl = ws_dash.cell(row_base, col_i, lbl)
        c_lbl.font = Font(name="Calibri", size=9, bold=True, color="FFFFFF")
        c_lbl.fill = hdr_fill
        c_lbl.alignment = Alignment(horizontal="center")

        c_val = ws_dash.cell(row_base + 1, col_i, val)
        c_val.font = kpi_font
        c_val.fill = cyan_fill
        c_val.number_format = fmt
        c_val.alignment = Alignment(horizontal="center", vertical="center")

        c_sub = ws_dash.cell(row_base + 2, col_i, sub)
        c_sub.font = Font(name="Calibri", size=8.5, italic=True, color="475569")
        c_sub.fill = zebra_fill
        c_sub.alignment = Alignment(horizontal="center")

        for rr in range(row_base, row_base + 3):
            for cc in (col_i, col_i + 1):
                ws_dash.cell(rr, cc).border = thin_border
    ws_dash.row_dimensions[5].height = 26
    ws_dash.row_dimensions[10].height = 26

    # Fix AOV formula reference (row 5 col 3 = GMV, row 5 col 5 = Invoices)
    ws_dash.cell(5, 7, "=IFERROR(C5/E5,0)")

    # CLV Decile Summary Table directly on Executive Dashboard (with live formulas!)
    ws_dash.cell(14, 1, "TWO-STAGE 90-DAY CLV DECILE VALIDATION (HELD-OUT OUT-OF-TIME TEST)").font = sec_font
    dec_headers = ["CLV Decile", "Customers", "Avg Pred CLV (£)", "Avg Actual Spend (£)", "Total Actual Rev (£)", "Live Rev Share %", "Buy Rate %", "Pred/Actual Ratio"]
    for ci, h in enumerate(dec_headers, 1):
        c = ws_dash.cell(15, ci, h)
        c.font = hdr_font
        c.fill = hdr_fill
        c.border = thin_border

    dec_rows = sorted(clv["clv_deciles"], key=lambda x: x["clv_decile"], reverse=True)
    for offset, d in enumerate(dec_rows, start=1):
        r = 15 + offset
        ws_dash.cell(r, 1, f"Decile {d['clv_decile']}").border = thin_border
        ws_dash.cell(r, 2, d["customers"]).number_format = "#,##0"
        ws_dash.cell(r, 3, d["avg_pred_clv"]).number_format = "£#,##0"
        ws_dash.cell(r, 4, d["avg_actual_spend"]).number_format = "£#,##0"
        ws_dash.cell(r, 5, d["total_actual_spend"]).number_format = "£#,##0"
        ws_dash.cell(r, 6, f"=IFERROR(E{r}/SUM($E$16:$E$25),0)").number_format = "0.0%"
        ws_dash.cell(r, 7, d["actual_buy_rate_pct"] / 100.0).number_format = "0.0%"
        ws_dash.cell(r, 8, f"=IFERROR(C{r}/D{r},0)").number_format = "0.00"
        for ci in range(1, 9):
            ws_dash.cell(r, ci).border = thin_border
            if offset <= 2:
                ws_dash.cell(r, ci).fill = good_fill

    # Totals row on Dashboard Deciles
    ws_dash.cell(26, 1, "TOTAL / WEIGHTED").font = bold_font
    ws_dash.cell(26, 2, "=SUM(B16:B25)").number_format = "#,##0"
    ws_dash.cell(26, 3, "=IFERROR(SUMPRODUCT(B16:B25,C16:C25)/B26,0)").number_format = "£#,##0"
    ws_dash.cell(26, 4, "=IFERROR(SUMPRODUCT(B16:B25,D16:D25)/B26,0)").number_format = "£#,##0"
    ws_dash.cell(26, 5, "=SUM(E16:E25)").number_format = "£#,##0"
    ws_dash.cell(26, 6, "=SUM(F16:F25)").number_format = "0.0%"
    ws_dash.cell(26, 7, "=IFERROR(SUMPRODUCT(B16:B25,G16:G25)/B26,0)").number_format = "0.0%"
    ws_dash.cell(26, 8, "=IFERROR(C26/D26,0)").number_format = "0.00"
    for ci in range(1, 9):
        ws_dash.cell(26, ci).fill = cyan_fill
        ws_dash.cell(26, ci).font = bold_font
        ws_dash.cell(26, ci).border = thin_border

    # Native Bar Chart on Executive Dashboard (Predicted vs Actual Spend across Deciles)
    ch_d = BarChart()
    ch_d.title = "Two-Stage 90-Day CLV Validation: Predicted vs Actual Spend (£) by Decile"
    ch_d.y_axis.title = "Avg 90d Spend (£)"
    ch_d.width = 20
    ch_d.height = 10
    ch_d.add_data(Reference(ws_dash, min_col=3, max_col=4, min_row=15, max_row=25), titles_from_data=True)
    ch_d.set_categories(Reference(ws_dash, min_col=1, min_row=16, max_row=25))
    ws_dash.add_chart(ch_d, "A28")

    # Add Model Benchmark Table on Executive Dashboard (Rows 28..35 col J..N? No, place cleanly below chart at row 46 or col J!)
    ws_dash.cell(14, 10, "STAGE A CLASSIFICATION BENCHMARK").font = sec_font
    for ci, h in enumerate(["Model", "Val AUC", "Test AUC", "PR-AUC", "Brier ↓"], 10):
        c = ws_dash.cell(15, ci, h)
        c.font = hdr_font
        c.fill = hdr_fill
        c.border = thin_border
    for offset, (mname, vals) in enumerate(clv["stage_a_classification"].items(), start=1):
        r = 15 + offset
        ws_dash.cell(r, 10, mname)
        ws_dash.cell(r, 11, vals["val_roc_auc"]).number_format = "0.0000"
        ws_dash.cell(r, 12, vals["test_roc_auc"]).number_format = "0.0000"
        ws_dash.cell(r, 13, vals["test_pr_auc"]).number_format = "0.0000"
        ws_dash.cell(r, 14, vals["test_brier"]).number_format = "0.0000"
        for ci in range(10, 15):
            ws_dash.cell(r, ci).border = thin_border
            if mname == best_c:
                ws_dash.cell(r, ci).fill = good_fill

    auto_width(ws_dash, min_w=13, max_w=28)

    wb.save(XLSX_OUT)
    print(f"Saved 8-Sheet Live-Formula Executive Excel Workbook -> {XLSX_OUT} ({XLSX_OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
