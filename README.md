# Ad-hoc Credit Risk Analysis

This is the kind of work a credit risk analyst does between scheduled reports. Someone asks a loose question ("can we raise limits for our good customers?", "are recent loans going bad faster?") and the job is to turn it into something measurable, run it, and come back with a recommendation a manager can act on. There are six such questions here, answered in SQL over a 3,953-loan consumer portfolio, and written up as a two-page memo aimed at leadership rather than a technical audience.

The data is synthetic and seeded, so every answer can be checked against a known ground truth. The headline result is that the application score has drifted: its population stability index between older and newer loans is 0.45, well past the 0.25 line where you would normally retrain. The full writeup is in [memo.pdf](memo.pdf), and [framing.md](framing.md) records how each vague question was turned into a concrete metric before any SQL was written.

## The questions and what I found

| Question | What I found | Query |
|---|---|---|
| Who is safe for a limit increase? | Prime and near-prime customers who pay on time and stay under 60% utilization run a 2.5-3.8% bad rate, so they are the group to extend. Hold the line on anyone already above their limit, and on subprime. | [q01](analysis/q01-limit-increase.sql) |
| Is underwriting drifting across vintages? | Measured at a fixed six months on book, prime loans written after the drift date are twice as likely to fall 30+ days past due (1.6% to 3.3%). Subprime moved too little to call. | [q02](analysis/q02-vintage-drift.sql) |
| Who should collections chase first? | Of accounts one to thirty days late, 38% cure within a month and 10% get worse. Subprime rolls forward about three times as often as prime (14.7% against 4.9%). | [q03](analysis/q03-roll-rate.sql) |
| Which loan size is riskiest? | The smallest loans, not the largest. At three months on book they run 5.2% versus 1.7% for the biggest band, which is the opposite of the usual "big loans go bad" intuition. | [q04](analysis/q04-amount-band.sql) |
| Has the application score become unstable? | Yes. PSI is 0.45, past the retrain threshold, with the recent book skewed toward lower scores. | [q05](analysis/q05-app-score-psi.sql) |
| If we had to pause one segment, which? | Subprime. It earns 9% of expected revenue but carries 13% of expected loss, the worst loss-to-revenue ratio of the three at 0.21. | [q06](analysis/q06-revenue-risk.sql) |

## Charts

Each chart leads with its conclusion in the title. Alt text is in [docs/charts/alt-text.md](docs/charts/alt-text.md).

| Score drift (Q5) | Limit by utilization (Q1) | Roll-forward by segment (Q3) |
|---|---|---|
| ![PSI](docs/charts/chart-q5-score-psi.png) | ![Limit](docs/charts/chart-q1-limit-utilization.png) | ![Roll](docs/charts/chart-q3-rollrate-segment.png) |

| Risk by loan size (Q4) | Revenue against loss (Q6) |
|---|---|
| ![Amount](docs/charts/chart-q4-amount-band.png) | ![Economics](docs/charts/chart-q6-revenue-risk.png) |

## How the analysis was done

The harder half of this work was deciding what to measure, not writing the SQL. A few decisions carry the whole thing:

1. Each question started vague, so the first step was always to fix the metric, the cohort, and the assumptions. That reasoning lives in [framing.md](framing.md).
2. Every snapshot is point in time. A payment made after a given date is not counted as paid on that date, so a historical snapshot never sees the future. Getting this wrong is the difference between a believable roll rate and one that reads 100%.
3. Delinquency means 30+ days past due everywhere. Good customers here pay a few days late every month, so a "one or more days late" rule would tag roughly 90% of the book and tell you nothing.
4. Vintage and loan-size comparisons are taken at a fixed loan age (months on book) rather than by calendar cohort. Without that, younger loans look healthier only because they have had less time to go bad.
5. The PSI is computed by hand with the same score bins for both periods, kept wide enough that no bin is empty and the log term stays finite.
6. The roll rate compares the delinquency bucket of each loan across two snapshots thirty days apart, and reports both how many worsen and how many cure.
7. The revenue and loss figures assume a 60% loss given default and read the interest rate as monthly. Both assumptions move the absolute numbers but not the ranking across segments, which is the point that matters for the recommendation.

## Running it

```bash
# locally, no cloud; runs all six analyses and prints every number
uv run --no-project --with duckdb python compute/run_analysis.py
uv run --no-project --with pandas --with matplotlib python charts/make_charts.py
uv run --no-project --with markdown --with weasyprint python build_memo_pdf.py
```

To run it on BigQuery, which is the stack the memo refers to, create a free sandbox dataset called `momo_demo`, upload the three CSVs in `data/` as tables named `customers`, `loans`, and `repayments` with schema auto-detection, then run each file in `analysis/`. The expected output is written at the top of every query.

## Layout

```
analysis/    six BigQuery queries, one per question, each with its assumptions and expected numbers
compute/     run_analysis.py, the DuckDB engine that produces the real numbers
charts/      plot_helpers.py and make_charts.py
docs/charts/ rendered PNGs and alt text
data/        three synthetic CSVs (customers, loans, repayments), seeded
memo.pdf, memo.md, framing.md, build_memo_pdf.py
```

## Limitations

The data is synthetic, which is a deliberate trade: there is no public dataset with clean, installment-level, point-in-time repayment history, and a seeded generator lets me check the SQL against a known answer. The loss given default and the monthly-rate reading are assumptions, though as noted they do not change the segment ranking. Monthly cohorts are small, between 50 and 190 loans, so a single month's number is noisy and the writeup leans on segment and era cuts instead. There is no collection-action data, so the roll rates are what was observed, not what collections effort changed; linking them to an actions table is the obvious next step.

## Stack

BigQuery SQL for the analysis, DuckDB with pandas and matplotlib for the offline compute and charts, and WeasyPrint for the memo PDF.
