-- ============================================================================
-- Q2 — Vintage Drift Diagnosis (underwriting)
-- ============================================================================
-- BUSINESS QUESTION: are recent origination cohorts performing worse at the same
--   age? Where (segment)? Do we need to tighten underwriting?
-- METRIC: 30+ DPD delinquency measured at MOB6 (months-on-book = 6), point-in-time
--   at each loan's OWN issue+6mo date, so every cohort is judged at the same age.
--
-- WHY 30+ AND WHY MOB6:
--   * 30+ DPD = a real missed cycle. A "1+ DPD" rule flags ~90% of loans here
--     because good payers routinely pay a few days late — that is noise, not risk.
--   * Fixing MOB removes SEASONING bias: a young cohort has had less time to go bad,
--     so comparing it to an old cohort at "today" is apples-to-oranges. Only loans
--     seasoned to MOB6 (issue+6mo <= as_of) are included.
--
-- EXPECTED OUTPUT (SEED=42):
--   By cohort: noisy month-to-month, 2%–13% (monthly cohorts are small, n=50-190).
--   By era x segment (the cleaner cut):
--     prime      pre 1.6%  -> post 3.3%  (DOUBLED after the score-drift date)
--     near_prime pre 6.0%  -> post 6.3%  (flat, within noise)
--     subprime   pre 13.3% -> post 8.8%  (down; small n=91 post -> treat as noise)
--
-- READ: the early-vintage deterioration signal is concentrated in PRIME/near-prime
--   originations after 2024-07; subprime is within sampling noise. Tighten prime/
--   near-prime underwriting; do not over-react on subprime from this alone.
-- CAVEAT: monthly cohorts are small -> wide confidence intervals; read the era cut,
--   not single months.
-- ============================================================================

DECLARE as_of       DATE DEFAULT DATE '2025-04-15';
DECLARE drift_start DATE DEFAULT DATE '2024-07-01';

-- ---- 2a. Vintage by cohort month -------------------------------------------
WITH base AS (
  SELECT l.loan_id,
         DATE_TRUNC(l.issue_date, MONTH)        AS cohort_month,
         DATE_ADD(l.issue_date, INTERVAL 6 MONTH) AS d6   -- this loan's MOB6 date
  FROM `momo_demo.loans` l
  WHERE DATE_ADD(l.issue_date, INTERVAL 6 MONTH) <= as_of -- seasoned to MOB6
),
dpd6 AS (
  SELECT b.loan_id, b.cohort_month,
         COALESCE(MAX(CASE WHEN r.due_date <= b.d6
                            AND (r.paid_date IS NULL OR r.paid_date > b.d6)
                           THEN DATE_DIFF(b.d6, r.due_date, DAY) END), 0) AS dpd_at_mob6
  FROM base b
  LEFT JOIN `momo_demo.repayments` r USING (loan_id)
  GROUP BY b.loan_id, b.cohort_month
)
SELECT cohort_month,
       COUNT(*)                                              AS loans_mob6,
       ROUND(AVG(IF(dpd_at_mob6 >= 30, 1, 0)), 3)            AS mob6_delinq_30plus
FROM dpd6
GROUP BY cohort_month
ORDER BY cohort_month;

-- ---- 2b. Localized cut: pre vs post drift, by segment ----------------------
-- (run separately) -----------------------------------------------------------
-- WITH base AS (
--   SELECT l.loan_id, c.segment, l.issue_date,
--          DATE_ADD(l.issue_date, INTERVAL 6 MONTH) AS d6
--   FROM `momo_demo.loans` l JOIN `momo_demo.customers` c USING (customer_id)
--   WHERE DATE_ADD(l.issue_date, INTERVAL 6 MONTH) <= as_of
-- ),
-- dpd6 AS (
--   SELECT b.loan_id, b.segment,
--          IF(b.issue_date < drift_start, 'pre_drift', 'post_drift') AS era,
--          COALESCE(MAX(CASE WHEN r.due_date <= b.d6
--                             AND (r.paid_date IS NULL OR r.paid_date > b.d6)
--                            THEN DATE_DIFF(b.d6, r.due_date, DAY) END), 0) AS dpd_at_mob6
--   FROM base b LEFT JOIN `momo_demo.repayments` r USING (loan_id)
--   GROUP BY b.loan_id, b.segment, era
-- )
-- SELECT segment, era, COUNT(*) AS loans,
--        ROUND(AVG(IF(dpd_at_mob6 >= 30, 1, 0)), 3) AS mob6_delinq_30plus
-- FROM dpd6 GROUP BY segment, era ORDER BY segment, era;
