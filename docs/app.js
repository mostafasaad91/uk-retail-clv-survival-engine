const I18N = {
  en: {
    tab_overview: '01 · QA & Weekly Forecast',
    tab_clv: '02 · Two-Stage CLV & SHAP',
    tab_survival: '03 · Survival & What-If Sim',
    tab_anomalies: '04 · Anomalies & SVD Basket',
    k_gmv: 'CLEAN GROSS GMV',
    k_auc: 'STACKING TEST AUC',
    k_clv: 'TOP 20% CLV SHARE',
    k_surv: '12M LOYAL SURVIVAL',
    k_anom: 'ANOMALY CANCEL SHARE',
    k_lift: 'MAX BASKET LIFT',
    p1_fc_eyebrow: 'TIME-SERIES · 98 COMPLETE WEEKS + 12W HOLDOUT + 8W FORWARD',
    p1_fc_title: 'Weekly Revenue Backtest & 8-Week Forecast (80% CI)',
    p1_geo_eyebrow: 'GLOBAL FOOTPRINT · 41 COUNTRIES',
    p1_geo_title: 'Top-5 Markets & SKU ABC Pareto',
    p1_qa_eyebrow: 'MULTI-SHEET EXCEL → SQLITE STAR SCHEMA RECONCILIATION',
    p1_qa_title: '1,067,371 Raw Rows → Zero Fan-Out Data QA Funnel',
    p2_dec_eyebrow: 'STAGE B · OUT-OF-TIME XGBOOST CLV VALIDATION',
    p2_dec_title: 'Predicted vs Actual 90-Day Spend Across Deciles',
    p2_shap_eyebrow: 'EXPLAINABLE AI · GLOBAL TREESHAP DRIVERS',
    p2_shap_title: 'Top Drivers of 90-Day Purchase Probability',
    p2_tbl_eyebrow: 'HELD-OUT TEST SNAPSHOT (2011-09-01) · TOP-250 SCORED VIPs',
    p2_tbl_title: 'Actionable 90-Day CLV Predictions & CRM Tier Queue',
    p3_km_eyebrow: 'KAPLAN-MEIER LIFECYCLE SURVIVAL · 5,852 CUSTOMERS',
    p3_km_title: '12-Month Customer Survival Probability by Loyalty Tier',
    p3_sim_eyebrow: 'INTERACTIVE CLV RETENTION SIMULATOR',
    p3_sim_title: 'CLV-Gated VIP Retention ROI Calculator',
    p3_coh_eyebrow: 'COHORT RETENTION MATRIX · MONTHS 0 TO 12',
    p3_coh_title: 'Monthly Acquisition Cohort Repeat Retention (%)',
    p4_anom_eyebrow: 'ISOLATION FOREST (TOP 2% = 118 ACCOUNTS) · 82.9% PCA VAR',
    p4_anom_title: 'Wholesale & Bulk-Cancellation Watchlist',
    p4_bsk_eyebrow: '32,557 INVOICES MINED · 20D TRUNCATEDSVD EMBEDDINGS',
    p4_bsk_title: 'High-Lift Market Basket Recommender (1,798 Bundles)',
  },
  ar: {
    tab_overview: '01 · الجودة والتوقع الأسبوعي',
    tab_clv: '02 · نموذج CLV و SHAP',
    tab_survival: '03 · تحليل البقاء والمحاكي',
    tab_anomalies: '04 · الشذوذ وسلة المشتريات',
    k_gmv: 'صافي المبيعات النظيفة',
    k_auc: 'دقة Stacking Test AUC',
    k_clv: 'حصة أعلى 20% VIP',
    k_surv: 'بقاء العملاء الأوفياء 12ش',
    k_anom: 'حصة الشواذ من الإلغاء',
    k_lift: 'أعلى رفع سلة مشتريات',
    p1_fc_eyebrow: 'سلاسل زمنية · 98 أسبوعاً + اختبار 12 أسبوعاً + توقع 8 أسابيع',
    p1_fc_title: 'التنبؤ الأسبوعي بالمبيعات ونطاق الثقة 80%',
    p1_geo_eyebrow: 'الانتشار الجغرافي · 41 دولة',
    p1_geo_title: 'أكبر 5 أسواق وتصنيف باريتو ABC للمنتجات',
    p1_qa_eyebrow: 'تنظيف شيتين إكسيل → مستودع SQLite Star Schema',
    p1_qa_title: 'قمع جودة البيانات من 1,067,371 صفاً بدون تكرار',
    p2_dec_eyebrow: 'المرحلة B · تقييم CLV على بيانات مستقبلية غير مرئية',
    p2_dec_title: 'الإنفاق المتوقع مقابل الفعلي عبر عشريات الـ CLV',
    p2_shap_eyebrow: 'الذكاء القابل للتفسير · محركات TreeSHAP',
    p2_shap_title: 'أقوى المتغيرات المؤثرة في احتمالية الشراء خلال 90 يوماً',
    p2_tbl_eyebrow: 'قائمة أعلى 250 عميل VIP من نموذج الـ 90 يوماً',
    p2_tbl_title: 'توقعات القيمة الدائمة وجدول استهداف CRM',
    p3_km_eyebrow: 'تحليل البقاء كابلان ماير · 5,852 عميلاً',
    p3_km_title: 'احتمالية استمرار العميل خلال 12 شهراً حسب شريحة الولاء',
    p3_sim_eyebrow: 'محاكي عائد الاحتفاظ التفاعلي',
    p3_sim_title: 'حاسبة عائد حملات الاحتفاظ لعملاء الـ VIP',
    p3_coh_eyebrow: 'مصفوفة الاحتفاظ بالأفواج · من الشهر 0 إلى 12',
    p3_coh_title: 'نسبة عودة العملاء الشهرية حسب شهر الاكتساب (%)',
    p4_anom_eyebrow: 'كشف الشذوذ Isolation Forest (أعلى 2% = 118 حساباً)',
    p4_anom_title: 'قائمة مراقبة تجار الجملة والمرتجعات الضخمة',
    p4_bsk_eyebrow: 'تعدين 32,557 فاتورة + تمثيل 20D TruncatedSVD',
    p4_bsk_title: 'محرك توصيات سلة المشتريات (1,798 حزمة)',
  },
};

let DATA = null;
let currentLang = 'en';
let revMode = 'weekly';
let geoMode = 'pareto';
let mlMode = 'shap';
const charts = {};

const fmtGbp = (n) => {
  if (n == null || Number.isNaN(n)) return '—';
  const abs = Math.abs(n);
  const sign = n < 0 ? '-' : '';
  if (abs >= 1e6) return `${sign}£${(abs / 1e6).toFixed(2)}M`;
  if (abs >= 1e3) return `${sign}£${(abs / 1e3).toFixed(1)}K`;
  return `${sign}£${Math.round(abs).toLocaleString()}`;
};

function getThemeColors() {
  const light = document.documentElement.getAttribute('data-theme') === 'light';
  return {
    text: light ? '#0f172a' : '#e2e8f0',
    muted: light ? '#475569' : '#94a3b8',
    grid: light ? 'rgba(15,23,42,0.08)' : 'rgba(255,255,255,0.07)',
    cyan: light ? '#0284c7' : '#00e5ff',
    violet: light ? '#7c3aed' : '#a78bfa',
    emerald: light ? '#059669' : '#10b981',
    amber: light ? '#d97706' : '#f59e0b',
    rose: light ? '#e11d48' : '#f43f5e',
  };
}

function destroyChart(id) {
  if (charts[id]) {
    charts[id].destroy();
    delete charts[id];
  }
}

function renderRevenueChart() {
  destroyChart('rev');
  const c = getThemeColors();
  const ctx = document.getElementById('chartRevenue');
  if (!ctx || !DATA) return;

  if (revMode === 'weekly') {
    const rows = DATA.weekly_forecast;
    charts.rev = new Chart(ctx, {
      type: 'line',
      data: {
        labels: rows.map((r) => r.date.slice(2)),
        datasets: [
          {
            label: 'Upper 80% CI',
            data: rows.map((r) => r.upper),
            borderColor: 'transparent',
            backgroundColor: 'rgba(0, 229, 255, 0.14)',
            pointRadius: 0,
            fill: '+1',
            tension: 0.25,
          },
          {
            label: 'Lower 80% CI',
            data: rows.map((r) => r.lower),
            borderColor: 'transparent',
            backgroundColor: 'transparent',
            pointRadius: 0,
            fill: false,
            tension: 0.25,
          },
          {
            label: 'Actual Weekly Revenue (£)',
            data: rows.map((r) => r.actual),
            borderColor: c.cyan,
            backgroundColor: c.cyan,
            borderWidth: 2.2,
            pointRadius: 1.8,
            tension: 0.22,
          },
          {
            label: 'Model Backtest / 8W Forecast (£)',
            data: rows.map((r) => r.forecast),
            borderColor: c.emerald,
            backgroundColor: c.emerald,
            borderDash: [6, 4],
            borderWidth: 2.6,
            pointRadius: 2.6,
            tension: 0.25,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: {
            labels: {
              color: c.muted,
              filter: (item) => !item.text.includes('CI'),
              font: { family: 'JetBrains Mono', size: 11 },
            },
          },
          tooltip: {
            callbacks: {
              label: (ctxItem) => (ctxItem.raw == null ? '' : `${ctxItem.dataset.label}: ${fmtGbp(ctxItem.raw)}`),
            },
          },
        },
        scales: {
          x: { ticks: { color: c.muted, maxTicksLimit: 10, font: { family: 'JetBrains Mono', size: 10 } }, grid: { color: c.grid } },
          y: {
            ticks: { color: c.muted, callback: (v) => fmtGbp(v), font: { family: 'JetBrains Mono', size: 10 } },
            grid: { color: c.grid },
          },
        },
      },
    });
  } else {
    const rows = DATA.monthly;
    charts.rev = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: rows.map((r) => r.month),
        datasets: [
          {
            label: 'Monthly Clean GMV (£)',
            data: rows.map((r) => r.revenue),
            backgroundColor: rows.map((r) => (r.revenue > 1000000 ? c.emerald : c.cyan)),
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { labels: { color: c.muted, font: { family: 'JetBrains Mono', size: 11 } } },
          tooltip: { callbacks: { label: (it) => `GMV: ${fmtGbp(it.raw)}` } },
        },
        scales: {
          x: { ticks: { color: c.muted, maxTicksLimit: 12, font: { family: 'JetBrains Mono', size: 10 } }, grid: { display: false } },
          y: { ticks: { color: c.muted, callback: (v) => fmtGbp(v), font: { family: 'JetBrains Mono', size: 10 } }, grid: { color: c.grid } },
        },
      },
    });
  }
}

function renderGeoParetoChart() {
  destroyChart('geo');
  const c = getThemeColors();
  const ctx = document.getElementById('chartGeoPareto');
  if (!ctx || !DATA) return;

  if (geoMode === 'pareto') {
    const abc = DATA.abc_pareto;
    const labels = Object.keys(abc);
    const totalSkus = labels.reduce((s, k) => s + abc[k].skus, 0);
    const totalRev = labels.reduce((s, k) => s + abc[k].revenue_gbp, 0);
    charts.geo = new Chart(ctx, {
      type: 'bar',
      data: {
        labels,
        datasets: [
          {
            label: '% of SKUs',
            data: labels.map((k) => Number(((abc[k].skus / totalSkus) * 100).toFixed(1))),
            backgroundColor: c.cyan,
            borderRadius: 6,
          },
          {
            label: '% of Revenue',
            data: labels.map((k) => Number(((abc[k].revenue_gbp / totalRev) * 100).toFixed(1))),
            backgroundColor: c.emerald,
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { labels: { color: c.muted, font: { family: 'JetBrains Mono', size: 11 } } } },
        scales: {
          x: { ticks: { color: c.muted, font: { family: 'JetBrains Mono', size: 10 } }, grid: { display: false } },
          y: { ticks: { color: c.muted, callback: (v) => `${v}%`, font: { family: 'JetBrains Mono', size: 10 } }, grid: { color: c.grid }, max: 80 },
        },
      },
    });
  } else {
    const rows = DATA.top5_countries;
    charts.geo = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: rows.map((r) => r.country),
        datasets: [
          {
            label: 'Avg Order Value (£)',
            data: rows.map((r) => r.avg_order_value_gbp),
            backgroundColor: [c.cyan, c.violet, c.emerald, c.amber, c.rose],
            borderRadius: 6,
          },
        ],
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { labels: { color: c.muted, font: { family: 'JetBrains Mono', size: 11 } } },
          tooltip: { callbacks: { label: (it) => `AOV: £${it.raw.toLocaleString()}` } },
        },
        scales: {
          x: { ticks: { color: c.muted, callback: (v) => `£${v}`, font: { family: 'JetBrains Mono', size: 10 } }, grid: { color: c.grid } },
          y: { ticks: { color: c.text, font: { family: 'JetBrains Mono', size: 11 } }, grid: { display: false } },
        },
      },
    });
  }
}

function renderDecilesChart() {
  destroyChart('dec');
  const c = getThemeColors();
  const ctx = document.getElementById('chartDeciles');
  if (!ctx || !DATA) return;
  const rows = [...DATA.clv.deciles].sort((a, b) => a.clv_decile - b.clv_decile);

  charts.dec = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: rows.map((r) => `D${r.clv_decile}`),
      datasets: [
        { label: 'Predicted 90d CLV (£)', data: rows.map((r) => r.avg_pred_clv), backgroundColor: c.cyan, borderRadius: 5 },
        { label: 'Actual 90d Spend (£)', data: rows.map((r) => r.avg_actual_spend), backgroundColor: c.emerald, borderRadius: 5 },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { labels: { color: c.muted, font: { family: 'JetBrains Mono', size: 11 } } } },
      scales: {
        x: { ticks: { color: c.muted, font: { family: 'JetBrains Mono', size: 10 } }, grid: { display: false } },
        y: { ticks: { color: c.muted, callback: (v) => fmtGbp(v), font: { family: 'JetBrains Mono', size: 10 } }, grid: { color: c.grid } },
      },
    },
  });
}

function renderShapBenchChart() {
  destroyChart('shap');
  const c = getThemeColors();
  const ctx = document.getElementById('chartShapBench');
  if (!ctx || !DATA) return;

  if (mlMode === 'shap') {
    const rows = DATA.clv.shap.slice(0, 8);
    charts.shap = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: rows.map((r) => r.feature),
        datasets: [
          {
            label: 'Mean |SHAP| Impact',
            data: rows.map((r) => r.mean_abs_shap),
            backgroundColor: rows.map((r) => (r.direction === 'increases_buy_prob' ? c.emerald : c.rose)),
            borderRadius: 5,
          },
        ],
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { ticks: { color: c.muted, font: { family: 'JetBrains Mono', size: 10 } }, grid: { color: c.grid } },
          y: { ticks: { color: c.text, font: { family: 'JetBrains Mono', size: 10 } }, grid: { display: false } },
        },
      },
    });
  } else {
    const cls = DATA.clv.classifiers;
    const names = Object.keys(cls).filter((k) => k !== 'Naive Baseline');
    charts.shap = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: names,
        datasets: [
          {
            label: 'Held-Out Test ROC-AUC',
            data: names.map((k) => cls[k].test_roc_auc),
            backgroundColor: names.map((k) => (k === DATA.clv.selected_classifier ? c.emerald : c.cyan)),
            borderRadius: 5,
          },
        ],
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { min: 0.74, max: 0.82, ticks: { color: c.muted, font: { family: 'JetBrains Mono', size: 10 } }, grid: { color: c.grid } },
          y: { ticks: { color: c.text, font: { family: 'JetBrains Mono', size: 10 } }, grid: { display: false } },
        },
      },
    });
  }
}

function renderSurvivalChart() {
  destroyChart('surv');
  const c = getThemeColors();
  const ctx = document.getElementById('chartSurvival');
  if (!ctx || !DATA) return;

  const curves = DATA.survival.km_curves || {};
  const names = Object.keys(curves);
  const maxM = 18;
  const labels = Array.from({ length: maxM + 1 }, (_, i) => `M${i}`);
  const palette = [c.emerald, c.cyan, c.rose, c.violet, c.amber];

  const datasets = names.slice(0, 3).map((name, idx) => {
    const map = new Map((curves[name] || []).map((pt) => [pt.month, pt.survival_pct]));
    const vals = labels.map((_, m) => (map.has(m) ? map.get(m) : null));
    const m12 = map.get(12);
    return {
      label: m12 != null ? `${name} (M12: ${m12.toFixed(1)}%)` : name,
      data: vals,
      borderColor: palette[idx % palette.length],
      borderWidth: idx === 0 ? 2.8 : 2.3,
      borderDash: idx === 2 ? [5, 4] : [],
      tension: 0.2,
      spanGaps: true,
      fill: false,
    };
  });

  charts.surv = new Chart(ctx, {
    type: 'line',
    data: { labels, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { labels: { color: c.muted, font: { family: 'JetBrains Mono', size: 11 } } } },
      scales: {
        x: { ticks: { color: c.muted, font: { family: 'JetBrains Mono', size: 10 } }, grid: { color: c.grid } },
        y: { min: 0, max: 105, ticks: { color: c.muted, callback: (v) => `${v}%`, font: { family: 'JetBrains Mono', size: 10 } }, grid: { color: c.grid } },
      },
    },
  });
}

function renderCohortMatrix() {
  const wrap = document.getElementById('cohortWrap');
  if (!wrap || !DATA || !DATA.cohorts.length) return;
  const cols = DATA.cohorts[0].months.length;
  let html = '<table class="cohort-table"><thead><tr><th>Cohort</th>';
  for (let i = 0; i < cols; i++) html += `<th>M${i}</th>`;
  html += '</tr></thead><tbody>';

  for (const row of DATA.cohorts) {
    html += `<tr><td class="mono" style="font-weight:700;color:var(--cyan);">${row.cohort}</td>`;
    row.months.forEach((v, idx) => {
      if (v == null) {
        html += '<td style="color:var(--dim);">—</td>';
      } else {
        const alpha = idx === 0 ? 0.52 : Math.min(0.85, Math.max(0.08, v / 55));
        const bg = idx === 0 ? `rgba(139,92,246,${alpha})` : `rgba(16,185,129,${alpha})`;
        html += `<td class="cohort-cell" style="background:${bg};">${v.toFixed(0)}%</td>`;
      }
    });
    html += '</tr>';
  }
  html += '</tbody></table>';
  wrap.innerHTML = html;
}

function renderVipTable() {
  const body = document.getElementById('vipTableBody');
  if (!body || !DATA) return;
  const q = (document.getElementById('vipSearch')?.value || '').trim().toLowerCase();
  const filt = document.getElementById('vipTierFilter')?.value || 'ALL';

  const rows = DATA.vip_table
    .filter((r) => {
      if (filt === 'D10' && r.decile !== 10) return false;
      if (filt === 'D9' && r.decile !== 9) return false;
      if (filt === 'INTL' && r.country === 'United Kingdom') return false;
      if (!q) return true;
      return r.id.toLowerCase().includes(q) || r.country.toLowerCase().includes(q);
    })
    .slice(0, 120);

  body.innerHTML = rows
    .map((r) => {
      const pCls = r.buy_prob >= 0.75 ? 'prob-high' : r.buy_prob >= 0.5 ? 'prob-cyan' : 'prob-med';
      return `<tr>
        <td><strong>#${r.id}</strong></td>
        <td>${r.country}</td>
        <td>${r.freq}</td>
        <td>${r.recency}d</td>
        <td>£${r.hist_rev.toLocaleString(undefined, { maximumFractionDigits: 0 })}</td>
        <td><span class="prob-pill ${pCls}">${(r.buy_prob * 100).toFixed(1)}%</span></td>
        <td class="cyan"><strong>£${r.pred_clv.toLocaleString(undefined, { maximumFractionDigits: 0 })}</strong></td>
        <td class="emerald">£${r.actual_90d.toLocaleString(undefined, { maximumFractionDigits: 0 })}</td>
        <td><span class="prob-pill prob-cyan">D${r.decile}</span></td>
      </tr>`;
    })
    .join('');
}

function renderAnomTable() {
  const body = document.getElementById('anomTableBody');
  if (!body || !DATA) return;
  const q = (document.getElementById('anomSearch')?.value || '').trim().toLowerCase();
  const rows = DATA.anomaly_table.filter((r) => !q || r.id.includes(q) || r.country.toLowerCase().includes(q));

  body.innerHTML = rows
    .map((r) => `<tr>
      <td><strong>#${r.id}</strong></td>
      <td>${r.country}</td>
      <td class="cyan">£${r.gross_rev.toLocaleString(undefined, { maximumFractionDigits: 0 })}</td>
      <td class="rose"><strong>£${r.canceled_val.toLocaleString(undefined, { maximumFractionDigits: 0 })}</strong></td>
      <td><span class="prob-pill ${r.cancel_ratio_pct >= 15 ? 'prob-risk' : 'prob-med'}">${r.cancel_ratio_pct.toFixed(1)}%</span></td>
      <td>${r.score.toFixed(3)}</td>
    </tr>`)
    .join('');
}

function renderBundleTable() {
  const body = document.getElementById('bundleTableBody');
  if (!body || !DATA) return;
  const q = (document.getElementById('bundleSearch')?.value || '').trim().toLowerCase();
  const rows = DATA.bundle_table
    .filter((r) => !q || r.prod_a.toLowerCase().includes(q) || r.prod_b.toLowerCase().includes(q) || r.sku_a.includes(q) || r.sku_b.includes(q))
    .slice(0, 120);

  body.innerHTML = rows
    .map((r) => `<tr>
      <td title="${r.prod_a}">${r.prod_a.slice(0, 28)}</td>
      <td title="${r.prod_b}">${r.prod_b.slice(0, 28)}</td>
      <td>${r.co_orders}</td>
      <td>${r.conf_pct.toFixed(1)}%</td>
      <td><span class="prob-pill prob-high">${r.lift.toFixed(2)}x</span></td>
      <td class="violet">${r.svd_cos.toFixed(1)}%</td>
    </tr>`)
    .join('');
}

function updateSimulator() {
  const vips = Number(document.getElementById('simTarget')?.value || 522);
  const cost = Number(document.getElementById('simCost')?.value || 25);
  const uplift = Number(document.getElementById('simUplift')?.value || 8) / 100;
  const margin = Number(document.getElementById('simMargin')?.value || 38) / 100;

  // Anchored to real D9-D10 average spend (£1,886/VIP for top 20%, scaling gently if expanded)
  const avgSpend = vips <= 522 ? 3088 : vips <= 1044 ? 1886 : 1380;
  const incRev = vips * avgSpend * uplift;
  const incMargin = incRev * margin;
  const budget = vips * cost;
  const net = incMargin - budget;
  const roi = budget > 0 ? net / budget : 0;

  document.getElementById('simTargetVal').textContent = `${vips.toLocaleString()} VIPs (${((vips / 5224) * 100).toFixed(1)}%)`;
  document.getElementById('simCostVal').textContent = `£${cost}`;
  document.getElementById('simUpliftVal').textContent = `+${(uplift * 100).toFixed(0)}%`;
  document.getElementById('simMarginVal').textContent = `${(margin * 100).toFixed(0)}%`;

  document.getElementById('simRevOut').textContent = fmtGbp(incRev);
  document.getElementById('simMarginOut').textContent = fmtGbp(incMargin);
  document.getElementById('simBudgetOut').textContent = fmtGbp(budget);
  const netEl = document.getElementById('simNetOut');
  netEl.textContent = fmtGbp(net);
  netEl.className = `mono ${net >= 0 ? 'emerald' : 'rose'}`;
  document.getElementById('simRoiBadge').textContent = `ROI ${roi.toFixed(1)}x`;
}

function applyLang(lang) {
  currentLang = lang;
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
  document.getElementById('langToggle').textContent = lang === 'ar' ? 'EN' : 'عربي';
  const dict = I18N[lang];
  document.querySelectorAll('[data-i18n]').forEach((el) => {
    const k = el.getAttribute('data-i18n');
    if (dict[k]) el.textContent = dict[k];
  });
}

function rerenderAllCharts() {
  renderRevenueChart();
  renderGeoParetoChart();
  renderDecilesChart();
  renderShapBenchChart();
  renderSurvivalChart();
}

document.addEventListener('DOMContentLoaded', async () => {
  if (new URLSearchParams(window.location.search).get('embed') === '1') {
    document.body.classList.add('embed-mode');
  }

  // Tabs
  document.querySelectorAll('.tab-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.tab-btn').forEach((b) => {
        b.classList.remove('active');
        b.setAttribute('aria-selected', 'false');
      });
      document.querySelectorAll('.tab-panel').forEach((p) => p.classList.remove('active'));
      btn.classList.add('active');
      btn.setAttribute('aria-selected', 'true');
      document.getElementById(`panel-${btn.dataset.tab}`)?.classList.add('active');
    });
  });

  // Theme & Lang
  document.getElementById('themeToggle')?.addEventListener('click', () => {
    const isLight = document.documentElement.getAttribute('data-theme') === 'light';
    document.documentElement.setAttribute('data-theme', isLight ? 'dark' : 'light');
    document.getElementById('themeToggle').textContent = isLight ? '☀' : '☾';
    rerenderAllCharts();
  });
  document.getElementById('langToggle')?.addEventListener('click', () => {
    applyLang(currentLang === 'en' ? 'ar' : 'en');
  });

  // Sub-toggles
  document.querySelectorAll('#revViewToggle .seg-btn').forEach((b) => {
    b.addEventListener('click', () => {
      document.querySelectorAll('#revViewToggle .seg-btn').forEach((x) => x.classList.remove('active'));
      b.classList.add('active');
      revMode = b.dataset.mode;
      renderRevenueChart();
    });
  });
  document.querySelectorAll('#geoParetoToggle .seg-btn').forEach((b) => {
    b.addEventListener('click', () => {
      document.querySelectorAll('#geoParetoToggle .seg-btn').forEach((x) => x.classList.remove('active'));
      b.classList.add('active');
      geoMode = b.dataset.mode;
      renderGeoParetoChart();
    });
  });
  document.querySelectorAll('#mlViewToggle .seg-btn').forEach((b) => {
    b.addEventListener('click', () => {
      document.querySelectorAll('#mlViewToggle .seg-btn').forEach((x) => x.classList.remove('active'));
      b.classList.add('active');
      mlMode = b.dataset.mode;
      renderShapBenchChart();
    });
  });

  // Filters & Simulator
  ['vipSearch', 'vipTierFilter'].forEach((id) => document.getElementById(id)?.addEventListener('input', renderVipTable));
  document.getElementById('anomSearch')?.addEventListener('input', renderAnomTable);
  document.getElementById('bundleSearch')?.addEventListener('input', renderBundleTable);
  ['simTarget', 'simCost', 'simUplift', 'simMargin'].forEach((id) => {
    document.getElementById(id)?.addEventListener('input', updateSimulator);
  });

  try {
    const res = await fetch('dashboard_data.json');
    DATA = await res.json();
    rerenderAllCharts();
    renderCohortMatrix();
    renderVipTable();
    renderAnomTable();
    renderBundleTable();
    updateSimulator();
  } catch (err) {
    console.error('Failed to load dashboard_data.json', err);
  }
});
