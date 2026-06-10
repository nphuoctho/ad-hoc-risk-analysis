# Consumer Credit Portfolio — Ad-hoc Risk Readout

**To:** Risk Policy & Collections leadership  **From:** Credit Risk Analytics
**As of:** 2025-04-15  ·  **Portfolio:** 3,953-loan consumer book (synthetic)  ·  Delinquency = 30+ DPD throughout

## TL;DR
- **The underwriting score has materially drifted (PSI 0.45) — recalibrate now, before it shows up in losses.**
- **There is safe room to grow:** prime / near-prime good-payers under 60% utilization run 2.5–3.8% bad rates.
- **Biggest caveat:** single synthetic snapshot; monthly cohorts are small, so read segment/era cuts, not single months.

## Background
Six ad-hoc questions — limit policy, underwriting drift, collections priority, amount-band risk, score stability, and segment economics — answered on one point-in-time cut. Snapshots are leakage-free (a payment made after a date does not count as paid on that date). One delinquency line, 30+ DPD, is used everywhere.

## Key findings
- **Score drift is the headline.** App-score PSI between pre- and post-July-2024 originations is **0.45** (>0.25 ⇒ retrain). The recent book skews to lower scores (sub-600 share 0.9% → 3.8%).
- **Headroom exists, read by segment × utilization.** Bad rate rises with exposure-to-limit. Prime good-payers below 60% utilization sit at **2.5–3.8%**; customers at ≥100% exposure run **5–16%**. (~50% of customers already carry exposure above their stated limit.)
- **Small loans, not large, are the riskiest band.** At a fixed 3-month age, the smallest amount tercile is **5.2%** 30+ delinquent vs **1.7%** for the largest — the opposite of the "big loan = adverse selection" intuition.
- **Roll is segment-driven.** Of 1-30 DPD accounts, 38% cure and 10% worsen over 30 days; **subprime rolls forward 14.7% vs prime 4.9%**.
- **Economics favour throttling subprime first.** Subprime is **9% of expected revenue but 13% of expected loss** (loss-to-revenue 0.21 — the worst of the three segments).

![App-score distribution drift](docs/charts/chart-q5-score-psi.png)

## Recommendations
1. **Recalibrate the application score** *(owner: Scorecard/Modeling)* — PSI 0.45 means cut-offs are stale. MOB6 outcomes have only partly moved, so we are still **ahead** of the loss; act before that closes.
2. **Extend limits selectively** *(owner: Risk Policy)* — raise limits for prime + near-prime good-payers under 60% utilization (**~366 customers**, bad rate ≤8%); **hold** every ≥100%-exposure customer and all subprime.
3. **Re-sequence collections by roll** *(owner: Collections)* — prioritise subprime and near-prime 1-30 accounts; they drive the bulk of forward roll (3× the prime rate), so the same effort prevents more 31+ inflow.

![Roll-forward from 1-30 DPD by segment](docs/charts/chart-q3-rollrate-segment.png)

## Methodology & assumptions
Synthetic 3,953-loan book. Revenue ≈ amount × monthly rate × term; loss ≈ exposure × default rate × **LGD 60% (assumed)**. Vintage and amount-band comparisons fix loan age (MOB) to remove seasoning. Default = observed `status='default'` (below ultimate, by seasoning).

## Limitations
Synthetic data; LGD and the monthly-rate convention are assumed — note the **segment ranking is insensitive to both**. Monthly cohorts are small (n = 50–190), so single-month moves are noise. No collection-action data, so roll rates are **observed**, not net of collections effort. **This isn't conclusive on subprime vintage drift** — the post-drift subprime sample (n = 91) sits within sampling noise.

*Appendix — full SQL (6 queries), all 5 charts, and reproduction steps: see the repository.*
