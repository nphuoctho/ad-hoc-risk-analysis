# MoMo Credit-Risk — Ad-hoc Analysis & Executive Memo

Ad-hoc credit-risk analysis on a **3,953-loan consumer portfolio**, answering six
ambiguously-framed business questions (limit policy, vintage drift, roll rate,
amount-band risk, score stability, segment economics) and delivering a **2-page
executive memo** with three quantified recommendations.

### 📄 [**Read the 2-page memo → `memo.pdf`**](memo.pdf)

> Built for the MoMo Credit-Risk Data Analytics Trainee application. Data is
> synthetic (reproducible, SEED=42) so ground truth is known and every query can be
> validated against it.

---

## The six questions

| # | Question | One-line answer | SQL |
|---|----------|-----------------|-----|
| Q1 | Who is safe for a **limit increase**? | Prime/near-prime good-payers under 60% utilization (2.5–3.8% bad rate); hold ≥100%-exposure and subprime | [q01](analysis/q01-limit-increase.sql) |
| Q2 | Is **underwriting drifting** (vintage)? | MOB6 noisy; prime early-vintage 30+ **doubled** post-drift (1.6%→3.3%); subprime within noise | [q02](analysis/q02-vintage-drift.sql) |
| Q3 | **Roll rate** — who should collections chase? | From 1-30 DPD: 38% cure / 10% roll forward; **subprime rolls 3× prime** (14.7% vs 4.9%) | [q03](analysis/q03-roll-rate.sql) |
| Q4 | Which **amount band** is worst? | **Small** loans riskiest at MOB3 (5.2% vs 1.7% large) — opposite of the naive hypothesis | [q04](analysis/q04-amount-band.sql) |
| Q5 | Has the **app-score** drifted (PSI)? | **PSI = 0.45 → retrain**; distribution shifted to lower scores | [q05](analysis/q05-app-score-psi.sql) |
| Q6 | **Revenue vs risk** — which segment to pause? | Subprime worst loss-to-revenue (0.21): 9% of revenue but 13% of loss | [q06](analysis/q06-revenue-risk.sql) |

**How each question was scoped (the ambiguity → metric step):** [`framing.md`](framing.md).

## Charts

Five conclusion-titled charts in [`docs/charts/`](docs/charts/) (alt text: [`alt-text.md`](docs/charts/alt-text.md)).

![App-score drift](docs/charts/chart-q5-score-psi.png)

## Repository layout

```
credit-risk-adhoc/
├── memo.pdf                    # 2-page executive readout (the headline deliverable)
├── memo.md                     # memo source
├── framing.md                  # how the 6 ambiguous asks were turned into metrics
├── analysis/                   # 6 BigQuery SQL queries (one per question)
├── charts/                     # plot_helpers.py + make_charts.py
├── docs/charts/                # rendered PNGs + alt text
├── data/                       # 3 synthetic CSVs (customers, loans, repayments)
├── compute/run_analysis.py     # DuckDB engine: runs all 6 analyses, prints real numbers
└── build_memo_pdf.py           # memo.md -> memo.pdf
```

## Reproduce

**Option A — locally (no cloud), DuckDB:**
```bash
uv run --no-project --with duckdb python compute/run_analysis.py     # prints every number
uv run --no-project --with pandas --with matplotlib python charts/make_charts.py
uv run --no-project --with markdown --with weasyprint python build_memo_pdf.py
```

**Option B — BigQuery (matches the memo's stated stack):**
1. Create a BigQuery sandbox dataset `momo_demo` (free, no card).
2. Load `data/customers.csv`, `data/loans.csv`, `data/repayments.csv` as tables
   `customers`, `loans`, `repayments` (Create table → Upload → Auto-detect schema).
3. Run each `analysis/q0*.sql`. The expected numbers are in each file's header.

## Key assumptions
- Delinquency = **30+ DPD** everywhere (a real missed cycle, not few-days lag).
- **Point-in-time**: a payment made after a snapshot date does not count as paid then.
- Revenue ≈ amount × **monthly** rate × term; loss ≈ exposure × default × **LGD 60%** (assumed).
- Vintage/amount comparisons **fix loan age (MOB)** to remove seasoning bias.

## Limitations
Synthetic data; LGD and rate convention assumed (segment ranking is insensitive to
both); small monthly cohorts (n=50–190) → read era/segment cuts, not single months;
no collection-action data → roll rates are observed, not net of collections effort.

---

## 🇻🇳 Tóm tắt tiếng Việt

Phân tích rủi ro tín dụng ad-hoc trên danh mục **3.953 khoản vay** tiêu dùng (data
synthetic, SEED=42), trả lời **6 câu hỏi business mơ hồ** mà một analyst trong team
Credit Risk gặp hằng ngày: nên tăng hạn mức cho ai, underwriting có đang xấu đi
không, collections nên ưu tiên nhóm nào, band khoản vay nào rủi ro nhất, điểm
app-score có drift không, và nếu phải dừng cho vay 1 segment thì segment nào hy sinh
ít doanh thu nhất.

**Kết quả chính:** điểm thẩm định đã drift mạnh (**PSI 0.45 → cần retrain**); còn dư
địa tăng hạn mức an toàn cho khách prime/near-prime tốt có utilization <60%; khoản
vay **nhỏ** mới là nhóm rủi ro nhất (không phải khoản lớn); subprime roll sang nợ
xấu nhanh gấp 3 lần prime.

Sản phẩm cuối: **memo 2 trang** (`memo.pdf`) + 6 file SQL (BigQuery) + 5 biểu đồ.
Điểm nhấn kỹ năng: cấu trúc lại đề mơ hồ thành metric rõ ràng (xem `framing.md`),
xử lý đúng **point-in-time** và **seasoning**, và nêu thẳng giới hạn của phân tích.

---

## CV bullet
> Conducted ad-hoc credit-risk analysis on a 3.9k-loan synthetic portfolio, answering
> six ambiguously-framed business questions (limit increase, vintage drift, roll rate,
> amount-band risk, score PSI, revenue-vs-risk). Flagged a 0.45 app-score PSI
> (retrain threshold) and identified a safe limit-increase cohort; delivered a 2-page
> executive memo with three quantified recommendations. SQL (BigQuery) + memo: [link]
