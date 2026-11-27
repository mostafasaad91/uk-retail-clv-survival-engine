<div align="center">

![1.067M-Row Retail CLV & Data Science Engine](assets/social-preview.png)

# 1.067M-Row UK Retail — Multi-Model Data Science, CLV & Market Basket Engine

**End-to-End Production Data Science Pipeline: Multi-Sheet Raw Excel (`1,067,371` Rows) → SQLite Star Schema (`9` Analytical Views) → Out-of-Time Two-Stage CLV Stacking Ensemble + TreeSHAP + Kaplan-Meier Survival + Isolation Forest + 20D TruncatedSVD Market Basket + Weekly Lag Forecast → `8` True AMOLED Figures + `8`-Sheet Live-Formula Executive Excel Workbook + Live 4-Page Web Dashboard**

[![pytest Suite](https://img.shields.io/badge/pytest_QA_Suite-4%2F4_Passing-10B981?style=flat&logo=pytest&logoColor=white)](tests/test_pipeline.py)
[![Live Dashboard](https://img.shields.io/badge/Live_Dashboard-4_Interactive_Pages-00E5FF?style=flat&logo=githubpages&logoColor=white)](https://mostafasaad91.github.io/retail-1m-clv-datascience-engine/)
[![Dataset Scale](https://img.shields.io/badge/UCI_Online_Retail_II-1,067,371_Rows_(2_Sheets)-8B5CF6?style=flat)](https://archive.ics.uci.edu/dataset/502/online+retail+ii)
[![Excel Workbook](https://img.shields.io/badge/Excel_Deliverable-8_Sheets_%7C_100%2B_Live_Formulas-10B981?style=flat&logo=microsoftexcel&logoColor=white)](outputs/Retail_1M_DataScience_Executive_Workbook.xlsx)
[![Story EN/AR](https://img.shields.io/badge/Project_Story-Bilingual_EN_%2F_AR-F59E0B?style=flat)](docs/PROJECT_STORY.md)

**[▶ Launch Live 4-Page Interactive Dashboard](https://mostafasaad91.github.io/retail-1m-clv-datascience-engine/)** · **[⬇ Download 8-Sheet Live-Formula Excel Workbook](https://github.com/mostafasaad91/retail-1m-clv-datascience-engine/raw/main/outputs/Retail_1M_DataScience_Executive_Workbook.xlsx)** · **[📖 Read Bilingual Case Study (EN / AR)](docs/PROJECT_STORY.md)**

</div>

---

## Executive Summary & Headline Proof Points

Built on the **official UCI Online Retail II Multi-Sheet Excel workbook** (`online_retail_II.xlsx`, `43.51 MB`, **1,067,371 real UK e-commerce transactions** spanning Dec 2009 – Dec 2011 across two native Excel tabs: `Year 2009-2010` and `Year 2010-2011`), this flagship Data Science system moves beyond descriptive BI into **five rigorous, leak-free predictive and unsupervised modeling engines** backed by a reconciled SQLite Star Schema and an executive-ready **8-sheet live-formula Excel workbook**.

| Domain | Verified Metric | Engineering & Business Proof |
| :--- | :---: | :--- |
| **Multi-Sheet Excel Ingestion & SQL QA** | **`1,067,371` → `776,575` clean lines** | Reconciled 2 native Excel tabs (`525,461` + `541,910` rows), preserving `19,494` canceled rows (`£719.7K`) as behavioral ML features, quarantining `243,007` guest IDs, `5,729` non-SKU fees & `26,057` exact duplicates → **`36,594` clean invoices (0 fan-out)** across **`5,852` customers**, **`4,619` SKUs**, **`41` countries**, **`£17,068,016.12` GMV**. |
| **Stage A — Out-of-Time 90d Buy Classifier** | **`0.7979` Test ROC-AUC** | **Stacking Ensemble** (selected on chronological Val AUC `0.8232`; `95% CI [0.7850, 0.8096]`, PR-AUC `0.7688`, Brier `0.1904`), outperforming Logistic (`0.7931`), LightGBM (`0.7816`), XGBoost (`0.7935`), Random Forest (`0.7960`), and Naive (`0.5000`). |
| **Stage B — Two-Stage 90-Day CLV Lift** | **`73.22%` Revenue Capture** | **XGBoost Regressor** (Test MAE `£394.21` vs Naive `£596.88`, Spearman ρ = `0.5490`). Top 20% predicted VIPs (Deciles 9–10) capture **`73.22%`** of all actual next-90-day revenue (**`59.98%`** in Decile 10 alone with `88.53%` buy rate vs Decile 1 `0.52%` share). |
| **Honest Retention ROI Economics** | **`68.0%` Campaign Loss Reduction** | Auditing a blanket £15 reactivation voucher across all `P(Buy) ≤ 0.50` dormant customers loses `-£15,025.62` (over-subsidizing low-AOV accounts). Validation-tuned threshold (`0.17`) cuts net loss to `-£4,808.22` — proving retention spend **must be CLV-gated to high-AOV VIPs**. |
| **Kaplan-Meier Survival & Cohorts** | **`89.41%` vs `25.22%` 12M Survival** | Month-12 survival probability $S(12)$: **Loyal (5+ orders) `89.41%`**, Repeat (2–4) `45.21%`, One-Time `25.22%` (UK `55.14%` vs International `58.12%`). Overall repeat buyer rate: **`72.35%`**. |
| **Isolation Forest Anomaly Watchlist** | **`67.26%` of All Canceled Value** | Top `2.0%` flagged accounts (`118` customers) explain **`34.83%`** of gross revenue and **`67.26%`** of all canceled value (`£484K+` in wholesale bulk returns), mapped in 2D PCA space (`82.9%` variance explained). |
| **TruncatedSVD Market Basket Engine** | **`31.63x` Max Lift · `1,798` Bundles** | Mined `32,557` multi-item invoices + `20D` TruncatedSVD SKU embeddings (`250` core SKUs) discovering `1,798` high-lift (`≥3x`) bundles — led by *Scandinavian Christmas Ornaments* (`31.63x`, `99.3%` SVD cosine) & *Regency Teacups* (`28.95x`, `99.9%` cosine). |
| **Weekly Revenue Time-Series Forecast** | **`13.78%` Holdout MAPE** | **LightGBM Lag Forecaster** (`£32,255` MAE) outperforms Naive Last-Week (`20.86%` MAPE), Ridge Fourier (`15.04%`), and 4W Rolling Avg (`13.97%`) over a 12-week unseen holdout; projects **`£1,250,440`** over the next 8 weeks. |

---

## End-to-End Architecture

```mermaid
flowchart LR
    A["Raw Multi-Sheet Excel<br/>online_retail_II.xlsx<br/>1,067,371 Rows · 2 Sheets"] --> B["SQLite Star Schema<br/>sql/01_retail_1m_warehouse.sql<br/>9 Views · 0 Fan-Out QA"]
    B --> C1["Two-Stage Out-of-Time CLV<br/>Stacking Ensemble + XGBoost<br/>TreeSHAP + Retention ROI"]
    B --> C2["Kaplan-Meier Survival<br/>& 24M Cohort Matrix"]
    B --> C3["Isolation Forest (2%)<br/>+ 2D PCA Anomaly Audit"]
    B --> C4["Association Lift (31.6x)<br/>+ 20D TruncatedSVD"]
    B --> C5["Weekly Revenue Forecast<br/>LightGBM Lags (13.78% MAPE)"]
    C1 & C2 & C3 & C4 & C5 --> D1["8 AMOLED PNG Figures<br/>outputs/figures/01..08.png"]
    C1 & C2 & C3 & C4 & C5 --> D2["8-Sheet Live-Formula Excel<br/>100+ Formulas + What-If Sim"]
    C1 & C2 & C3 & C4 & C5 --> D3["Live 4-Page Web Dashboard<br/>GitHub Pages · EN/AR · AMOLED"]
```

### Zero-Leakage Data Science Discipline
1. **Strict Chronological Multi-Snapshot Validation:** Three temporal cutoffs (`Train: 2011-03-01` → `Val: 2011-06-01` → `Test: 2011-09-01`), each predicting strictly unobserved forward 90-day purchase behavior and spend. All scalers and models are fitted solely on historical features prior to each cutoff.
2. **Model Selection Strictly on Validation Split:** Hyperparameter/model winners (`Stacking Ensemble` for Stage A classification, `XGBoost Regressor` for Stage B spend) are selected exclusively on the validation snapshot before a single untouched evaluation on the held-out test snapshot with **95% bootstrap confidence intervals** (`n=400` resamples).
3. **Behavioral Cancellation Preservation:** Instead of blindly discarding `19,494` credit-note / canceled rows (`Invoice LIKE 'C%'`), SQL view `v_customer_cancellation_behavior` engineers per-customer cancellation frequency and canceled value (`£719,652.98`) as predictive risk signals for both CLV and Isolation Forest anomaly detection.
4. **Slice & Calibration Audits:** Audited across UK (`n=4,773`, AUC `0.7973`) vs International (`n=451`, AUC `0.8011`) and Frequency segments (Power VIP 6+ orders: `73.57%` buy rate, AUC `0.7690`), paired with 10-bin reliability calibration curves and Brier scores.

---

## Visual Proof Gallery (8 True AMOLED Figures)

### 1. Multi-Sheet Ingestion QA Funnel & 24-Month GMV Trajectory
![1.067M-Row Multi-Sheet Excel QA Funnel & Monthly GMV](outputs/figures/01_million_row_qa_funnel.png)

### 2. Kaplan-Meier Survival Curves & 12-Month Cohort Retention Heatmap
![Kaplan-Meier Customer Survival & Cohort Retention](outputs/figures/02_cohort_survival_kaplan_meier.png)

### 3. Stage A — Out-of-Time 90-Day Repeat-Purchase Benchmark & Reliability Calibration
![Stage A Classification ROC-AUC Benchmark & Calibration](outputs/figures/03_clv_classification_roc_calibration.png)

### 4. Stage B — Two-Stage 90-Day CLV Decile Validation & Cumulative Revenue Gains
![Stage B Two-Stage CLV Decile Lift & Lorenz Capture](outputs/figures/04_clv_regression_decile_lift.png)

### 5. Explainable AI (TreeSHAP) — Global Drivers & Local VIP vs Dormant Contrast
![TreeSHAP Global Feature Drivers & Local Waterfall Contrast](outputs/figures/05_shap_clv_explainability.png)

### 6. Unsupervised Anomaly Detection — Isolation Forest Wholesale & Bulk-Return Audit
![Isolation Forest 2D PCA & Bulk-Cancellation Frontier](outputs/figures/06_isolation_forest_anomalies.png)

### 7. SKU Intelligence — Market Basket Association Lift, 20D SVD & ABC Pareto
![Market Basket Lift, TruncatedSVD Cosine & ABC Pareto](outputs/figures/07_svd_market_basket_network.png)

### 8. Weekly Revenue Time-Series Backtest (12-Week Unseen Holdout + 8-Week Forward Forecast)
![Weekly Revenue Forecast & 80% Confidence Band](outputs/figures/08_weekly_revenue_timeseries_forecast.png)

---

## 8-Sheet Live-Formula Executive Excel Workbook

Download directly: **[`outputs/Retail_1M_DataScience_Executive_Workbook.xlsx`](https://github.com/mostafasaad91/retail-1m-clv-datascience-engine/raw/main/outputs/Retail_1M_DataScience_Executive_Workbook.xlsx)** (`96 KB`, generated programmatically via `openpyxl` with **100+ live Excel formulas**, **4 native Excel charts**, conditional formatting, and zero hardcoded summary outputs).

| Sheet # | Tab Name | Contents & Live Formula Architecture |
| :---: | :--- | :--- |
| **1** | `Executive_Summary` | Cross-sheet KPI cockpit pulling live `SUM` / `AVERAGE` / `COUNTIF` metrics from QA, Monthly, Decile & Forecast sheets + embedded headline scorecard. |
| **2** | `Data_QA_Audit` | Full reconciliation waterfall from `1,067,371` multi-sheet raw Excel rows → `776,575` clean deduplicated lines with live `% of Raw` formulas. |
| **3** | `Monthly_KPIs_Forecast` | 24-month GMV, invoice, customer & AOV series + 12-week holdout & 8-week forward forecast table with native Line Chart. |
| **4** | `CLV_Model_Leaderboard` | Complete Stage A Classification (ROC-AUC, 95% CI, PR-AUC, Brier) + Stage B Regression (MAE, RMSE, Spearman ρ) + Decile Lift table + native Bar Chart. |
| **5** | `Top500_VIP_CLV_List` | Actionable Top-500 CRM scoring table (Customer ID, Country, Buy Probability, Expected 90d CLV, Actual Spend, Action Tier) with dynamic `IF` segmentation formulas. |
| **6** | `Anomaly_Watchlist` | All `118` Isolation Forest flagged accounts (`34.83%` of GMV, `67.26%` of canceled value) sorted by anomaly severity with live cancellation-ratio formulas. |
| **7** | `Market_Basket_SKU_ABC` | Top high-lift co-purchase bundles (`31.63x` max lift, `99.9%` SVD cosine) alongside full `4,619`-SKU ABC Pareto (`A: 650`, `B: 982`, `C: 2,987`) + native Pareto Chart. |
| **8** | `What_If_CLV_Simulator` | **Interactive Retention ROI & Margin Simulator** with editable input cells (Campaign Cost £, Gross Margin %, Target Uplift %, VIP Threshold) + live 2D Sensitivity Matrix (`Data Table` style formulas). |

---

## Repository Structure

```text
retail-1m-clv-datascience-engine/
├── .github/workflows/ci.yml              # GitHub Actions pytest CI (green passing)
├── assets/social-preview.png             # 1280x640 True AMOLED GitHub social banner
├── docs/
│   ├── PROJECT_STORY.md                  # Bilingual (EN / AR) executive case study
│   ├── index.html                        # Live 4-page AMOLED Web Dashboard (GitHub Pages)
│   ├── styles.css                        # True AMOLED + Light theme + RTL Arabic support
│   ├── app.js                            # Interactive Chart.js, What-If Simulator & Search Tables
│   └── dashboard_data.json               # Compact verified JSON payload powering live UI
├── outputs/
│   ├── figures/01..08_*.png              # 8 publication-grade True AMOLED charts
│   ├── star_schema/                      # Exported clean Star Schema summary CSVs
│   ├── Retail_1M_DataScience_Executive_Workbook.xlsx  # 8-sheet live-formula Excel
│   ├── metrics.json                      # Single source of truth for every metric
│   ├── clv_vip_predictions_top500.csv    # Top 500 predicted 90-day VIPs
│   ├── anomaly_watchlist.csv             # 118 Isolation Forest flagged accounts
│   ├── sku_recommendations.csv           # 1,798 high-lift SVD market basket bundles
│   ├── weekly_revenue_forecast.csv       # 98W history + 12W holdout + 8W forecast
│   └── cohort_retention_matrix.csv       # 24-month cohort retention matrix
├── scripts/
│   ├── download_retail_data.py           # Downloads official UCI Online Retail II (.xlsx)
│   └── export_dashboard_data.py          # Compiles live dashboard JSON payload
├── sql/
│   └── 01_retail_1m_warehouse.sql        # 9 SQLite analytical views & Star Schema QA
├── src/
│   ├── run_pipeline.py                   # Full 7-stage SQL + Multi-Model DS + 8-chart engine
│   └── build_excel_workbook.py           # 8-sheet openpyxl live-formula workbook generator
├── tests/
│   └── test_pipeline.py                  # Automated QA, zero-fanout, ML & Excel pytest suite
└── requirements.txt
```

---

## Reproduce Locally in 4 Commands

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Download the official 43.5 MB multi-sheet UCI Online Retail II Excel dataset
python scripts/download_retail_data.py

# 3. Run the full SQLite Star Schema + 5-Model Data Science + 8-Chart + 8-Sheet Excel pipeline
python src/run_pipeline.py && python src/build_excel_workbook.py && python scripts/export_dashboard_data.py

# 4. Run the automated verification suite (zero-fanout SQL, ML benchmarks, Excel formula audit)
python -m pytest -v tests/test_pipeline.py
```

---

## Author

**Mostafa Saad** — Data Analyst, BI/ML Specialist & Football Data Analyst  
- 🌐 **Live Portfolio:** [mostafasaad91.github.io](https://mostafasaad91.github.io/)  
- 📊 **Live Dashboard:** [mostafasaad91.github.io/retail-1m-clv-datascience-engine](https://mostafasaad91.github.io/retail-1m-clv-datascience-engine/)  
- 💼 **LinkedIn:** [linkedin.com/in/mostafa-saad-171086191](https://www.linkedin.com/in/mostafa-saad-171086191/)  
- 🐙 **GitHub:** [github.com/mostafasaad91](https://github.com/mostafasaad91)
