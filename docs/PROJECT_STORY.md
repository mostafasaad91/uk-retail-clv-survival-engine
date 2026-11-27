# Project Story — 1.067M-Row UK Retail CLV & Multi-Model Data Science Engine

**[English Case Study](#english-executive-case-study)** | **[القصة الكاملة بالعربية](#القصة-الكاملة-بالعربية)**

---

## English Executive Case Study

### 1. The Real-World Business Problem
A UK multi-channel online gift & homeware retailer accumulated **1,067,371 transaction lines** across two years (`2009–2011`) stored in two separate multi-sheet Excel workbooks (`Year 2009-2010`: `525,461` rows; `Year 2010-2011`: `541,910` rows). Leadership faced five concrete strategic questions that simple pivot tables could not answer:

1. **Data Integrity:** How much of the raw 1M+ row log is real product revenue versus guest checkouts, shipping/bank fees, credit-note cancellations, and exact duplicate exports?
2. **Forward 90-Day CLV Targeting:** Which existing customers will actually buy again in the next 90 days, how much will they spend, and does sending blanket reactivation vouchers make or lose money?
3. **Retention Survival Risk:** At what exact point in the customer lifecycle do one-time buyers churn versus loyal B2B/wholesale repeat accounts?
4. **Wholesale Return Leakage:** Are a tiny handful of anomalous accounts driving a disproportionate share of `£719.7K` in canceled/returned orders?
5. **Cross-Sell & Revenue Planning:** Which SKU pairs truly co-occur far above random chance, and what is the realistic 8-week revenue forecast heading into peak season?

### 2. Engineering & Data Science Architecture
- **Multi-Sheet Excel → SQLite Star Schema (`sql/01_retail_1m_warehouse.sql`):** Rather than blindly deleting canceled invoices (`19,494` rows worth `£719,652.98`), we quarantined `243,007` guest rows, `5,729` non-product fee codes, and `26,057` exact duplicates into an auditable QA funnel (`v_million_row_qa_audit`) while **preserving cancellation behavior** in `v_customer_cancellation_behavior` as a high-signal ML feature. Clean deduplicated sales reconciled to **`776,575` lines**, **`36,594` invoices (zero fan-out)**, **`5,852` customers**, **`4,619` SKUs**, **`41` countries**, and **`£17,068,016.12` GMV**.
- **Strict Out-of-Time Two-Stage CLV Engine (Zero Leakage):** Built across three chronological snapshots (`Train: 2011-03-01`, `Val: 2011-06-01`, `Test: 2011-09-01`).
  - **Stage A (Buy Probability):** Selected **Stacking Ensemble** on Validation AUC (`0.8232`), achieving **`0.7979` Held-Out Test ROC-AUC** (`95% CI [0.7850, 0.8096]`, PR-AUC `0.7688`, Brier `0.1904`) with stable cross-slice performance across UK (`0.7973`) and International (`0.8011`) accounts.
  - **Stage B (Expected 90d Spend):** Selected **XGBoost Regressor** (`MAE £394.21` vs Naive `£596.88`, Spearman ρ = `0.5490`). The **Top 20% predicted VIPs (Deciles 9–10) captured `73.22%` of all actual next-90-day revenue** (`59.98%` in Decile 10 alone with an `88.53%` repeat purchase rate).
  - **Honest Retention ROI Finding:** Sending a blanket `£15` reactivation voucher to every dormant customer (`P(Buy) ≤ 0.50`) produces a net loss of **`-£15,025.62`** because low-AOV accounts cannot pay back the voucher cost. Tuning the decision threshold on the validation set (`0.17`) cuts campaign loss by **`68.0%`** (`-£4,808.22`), proving retention incentives must be **CLV-gated exclusively to high-AOV VIPs**.
- **Explainable AI (TreeSHAP):** `frequency_orders` (`0.437`), `recency_days` (`0.262`), `log_monetary` (`0.245`), `mean_gap_days` (`0.229`), and `recency_ratio` (`0.184`) dominate buy probability.
- **Kaplan-Meier Survival Analysis:** Month-12 survival probability $S(12)$ separates **Loyal 5+ Order customers (`89.41%`)** from Repeat 2–4 (`45.21%`) and One-Time buyers (`25.22%`).
- **Isolation Forest Anomaly Detection (Top 2%):** `118` flagged accounts represent **`34.83%` of total revenue** and **`67.26%` of all canceled value** (`£484K+`), mapped in 2D PCA (`82.9%` variance explained).
- **Market Basket Association Lift & 20D TruncatedSVD:** Discovered **`1,798` high-lift (`≥3x`) bundles** across `32,557` multi-item invoices — peaking at **`31.63x` lift** (`99.3%` SVD cosine) for Scandinavian Christmas Ornaments and **`28.95x` lift** (`99.9%` cosine) for Regency Teacup sets.
- **Weekly Revenue Forecast:** **LightGBM Lag Forecaster** achieved **`13.78%` MAPE** on a 12-week unseen holdout (beating Naive `20.86%` and Ridge Fourier `15.04%`), forecasting **`£1,250,440`** over the next 8 weeks.

### 3. Executive Deliverables
1. **Live 4-Page Interactive Web Dashboard:** [mostafasaad91.github.io/retail-1m-clv-datascience-engine](https://mostafasaad91.github.io/retail-1m-clv-datascience-engine/) (True AMOLED + Light mode + EN/AR toggle + Interactive What-If CLV Simulator + Searchable VIP, Anomaly & Basket tables).
2. **8-Sheet Live-Formula Executive Excel Workbook:** `outputs/Retail_1M_DataScience_Executive_Workbook.xlsx` (`100+` dynamic Excel formulas, `4` native charts, interactive `What_If_CLV_Simulator`).
3. **8 Publication-Grade AMOLED Visuals & Automated `pytest` CI Pipeline.**

---

## القصة الكاملة بالعربية

### ١. المشكلة البيزنس والبيانات الحقيقية
لدينا داتا حقيقية ضخمة لمتجر تجزئة بريطاني أونلاين (**UCI Online Retail II**) حجمها **1,067,371 صف معاملة** موزعة على **شيتين إكسيل منفصلين** (`Year 2009-2010` فيها `525,461` صف و `Year 2010-2011` فيها `541,910` صف) بحجم `43.5 MB`.

الهدف لم يكن مجرد داشبورد وصفي، بل بناء **منظومة Data Science متكاملة** تجمع بين **Multi-Sheet Excel + SQL Star Schema + Python Advanced ML** للإجابة على 5 أسئلة استراتيجية:
1. تنقية الداتا الضخمة بدون ضياع إشارات الإلغاءات والمرتجعات (`19,494` صف ملغي بقيمة `£719.7K`).
2. التنبؤ بقيمة العميل خلال الـ 90 يوم القادمين (**Two-Stage Out-of-Time CLV**) مع منع أي تسريب زمني (**Zero Data Leakage**).
3. قياس احتمالية بقاء العملاء عبر الزمن باستخدام **تحليل البقاء (Kaplan-Meier Survival Analysis)**.
4. كشف الحسابات الشاذة وتجار الجملة أصحاب المرتجعات الضخمة باستخدام **Isolation Forest + PCA**.
5. اكتشاف أقوى حزم البيع المشترك (**Market Basket Lift + 20D TruncatedSVD**) والتنبؤ بالمبيعات الأسبوعية لـ 8 أسابيع قادمة.

### ٢. أبرز النتائج بالأرقام الموثّقة
- **تنظيف وبناء مستودع SQL (`0 Fan-Out`):** من `1,067,371` صف خام إلى **`776,575` سطر مبيعات نظيف** و **`36,594` فاتورة** عبر **`5,852` عميل** و **`4,619` منتج** في **`41` دولة** بإجمالي مبيعات **`£17.07M`** — مع حفظ سجل الإلغاءات كـ Feature سلوكي في الموديلات.
- **موديل CLV ثنائي المرحلة (Stacking Ensemble + XGBoost):**
  - مرحلة احتمال الشراء (Stage A): **Stacking Ensemble** حقق **`0.7979` Test ROC-AUC** (`95% CI [0.7850, 0.8096]`) وتفوّق على Logistic و LightGBM و XGBoost و Random Forest.
  - مرحلة قيمة الإنفاق (Stage B): أعلى **20% من العملاء المتوقعين (Deciles 9–10)** حققوا فعلياً **`73.22%`** من إجمالي إيرادات الـ 90 يوم التالية (وأعلى 10% وحدهم حققوا **`59.98%`** بمعدل شراء فعلي `88.53%`).
  - **اكتشاف ROI واقعي ومهم:** توزيع قسائم `£15` عشوائياً على كل العملاء الخاملين يسبّب خسارة صافية `-£15,026`، بينما ضبط عتبة القرار على بيانات الـ Validation (`0.17`) يقلّص الخسارة بنسبة **`68.0%`** ويُثبت أن ميزانية الاسترجاع يجب أن تقتصر فقط على عملاء الـ VIP ذوي متوسط الفاتورة العالي.
- **تحليل البقاء (Kaplan-Meier):** احتمالية استمرار العميل بعد 12 شهراً تصل إلى **`89.41%`** للعملاء الأوفياء (5+ طلبات) مقابل **`25.22%`** فقط لعملاء الطلب الواحد.
- **كشف الشذوذ (Isolation Forest Top 2%):** `118` حساباً فقط يمثّلون **`34.83%`** من الإيرادات و **`67.26%`** من إجمالي قيمة الإلغاءات والمرتجعات (`£484K+`).
- **البيع المشترك والتنبؤ الأسبوعي:** **`1,798` حزمة منتج** بـ Lift أعلى من 3 أضعاف (الحد الأقصى **`31.63x`** وتشابه SVD **`99.9%`**)، وموديل **LightGBM Lag Forecaster** حقق **`13.78%` MAPE** (أفضل من Baseline `20.86%`) بتوقع **`£1.25M`** خلال 8 أسابيع قادمة.

### ٣. مخرجات المشروع الجاهزة للعرض
- **داشبورد تفاعلي مباشر (4 صفحات AMOLED + عربي/إنجليزي + محاكي What-If):** [افتح الداشبورد المباشر](https://mostafasaad91.github.io/retail-1m-clv-datascience-engine/)
- **ملف إكسيل تنفيذي من 8 شيتات بأكثر من 100 معادلة حية و4 تشارتات:** `outputs/Retail_1M_DataScience_Executive_Workbook.xlsx`
- **8 رسوم بيانية AMOLED احترافية + اختبارات pytest تلقائية على GitHub Actions.**
