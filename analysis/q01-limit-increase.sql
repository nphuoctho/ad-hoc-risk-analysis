-- ============================================================================
-- Q1 — Limit Increase Strategy (credit policy)
-- ============================================================================
-- BUSINESS QUESTION: which segments/cohorts are safe to give a limit increase,
--   which are not, and how aggressive can we be?
-- METRIC: customer-level 30+ DPD "bad rate", sliced by segment x utilization.
--
-- DEFINITIONS / ASSUMPTIONS (state these in interview):
--   * as_of = 2025-04-15 (point-in-time cut-off; nothing observed after it).
--   * DPD   = days past due of the OLDEST unpaid installment already due.
--   * "good payer" = a customer whose worst loan DPD < 30 at as_of (no real
--                    missed cycle; a few days' processing lag is NOT delinquency).
--   * "utilization" = total loan exposure / credit_limit. These are INSTALLMENT
--                    loans, so this is an exposure-to-limit ratio, NOT revolving
--                    utilization. It can exceed 100% (customer holds loans summing
--                    above their stated limit) — itself a limit-management flag.
--   * rolled to the CUSTOMER because one customer can hold several loans; a single
--     delinquent loan should taint the whole relationship.
--
-- EXPECTED OUTPUT (SEED=42, 3953 loans / ~2.0k customers):
--   prime  bad-rate 2.5%–5.2% (lowest at 60-100% util);
--   near_prime 7.3%–15.8% (worst at >=100% exposure);
--   subprime high & noisy (small n in low buckets);
--   ~50% of customers already sit at >=100% exposure.
--
-- RECOMMENDATION: raise limits for PRIME + NEAR_PRIME good payers at utilization
--   < 60% (bad-rate <= ~8%); HOLD everyone at >=100% exposure and all subprime.
--
-- DEFEND: "LEFT JOIN keeps every loan in the denominator even when it has no
--   overdue installment; MAX(DPD) per customer takes their worst loan."
-- ============================================================================

DECLARE as_of DATE DEFAULT DATE '2025-04-15';

WITH loan_dpd AS (
  -- DPD per loan at as_of. point-in-time: an installment counts as unpaid when it
  -- is never paid OR paid after as_of (its payment has not happened yet as of as_of).
  SELECT
    l.loan_id, l.customer_id, l.amount,
    COALESCE(MAX(CASE WHEN r.due_date <= as_of
                       AND (r.paid_date IS NULL OR r.paid_date > as_of)
                      THEN DATE_DIFF(as_of, r.due_date, DAY) END), 0) AS dpd
  FROM `momo_demo.loans` l
  LEFT JOIN `momo_demo.repayments` r ON r.loan_id = l.loan_id
  GROUP BY l.loan_id, l.customer_id, l.amount
),
cust AS (                       -- roll loan -> customer
  SELECT d.customer_id, c.segment, c.credit_limit,
         SUM(d.amount) AS exposure,
         MAX(d.dpd)    AS worst_dpd
  FROM loan_dpd d
  JOIN `momo_demo.customers` c USING (customer_id)
  GROUP BY d.customer_id, c.segment, c.credit_limit
),
bucketed AS (
  SELECT *,
    CASE WHEN SAFE_DIVIDE(exposure, credit_limit) < 0.30 THEN '1_low <30%'
         WHEN SAFE_DIVIDE(exposure, credit_limit) < 0.60 THEN '2_mid 30-60%'
         WHEN SAFE_DIVIDE(exposure, credit_limit) < 1.00 THEN '3_high 60-100%'
         ELSE '4_over >=100%' END AS util_bucket
  FROM cust
)
SELECT
  segment, util_bucket,
  COUNT(*)                                                  AS customers,
  COUNTIF(worst_dpd < 30)                                   AS good_payers,
  ROUND(SAFE_DIVIDE(COUNTIF(worst_dpd >= 30), COUNT(*)), 3) AS bad_rate_30plus
FROM bucketed
GROUP BY segment, util_bucket
ORDER BY segment, util_bucket;
