-- ============================================================================
-- Q4 — Amount Band Risk (pricing / policy)
-- ============================================================================
-- BUSINESS QUESTION: small / medium / large loans — which band is worst, and is
--   any band deteriorating? Hypothesis for why?
-- METRIC: 30+ DPD at a FIXED maturity (MOB3 = issue+3mo), by amount tercile and
--   origination era (pre/post the 2024-07 score-drift date).
--
-- WHY MOB3-FIXED, NOT A RAW TIME TREND:
--   delinquency by raw cohort month mixes maturity with calendar time — recent
--   cohorts look "better" only because they are younger (seasoning). Measuring all
--   bands at the same age (MOB3) makes the comparison fair. Era split reads change.
--
-- EXPECTED OUTPUT (SEED=42), MOB3 30+ rate:
--   band 1 (small  1.2k-18k)   5.2%   (pre 5.3% / post 5.1%)
--   band 2 (mid    18k-42k)    3.3%   (pre 3.0% / post 3.7%)
--   band 3 (large  42k-152k)   1.7%   (pre 1.4% / post 2.1%)
--
-- FINDING: SMALL loans are the riskiest (3x the large band) — the OPPOSITE of the
--   naive "large loan = high-need adverse selection" hypothesis. Reason: small loans
--   concentrate in subprime / low-limit customers (small amount is a proxy for thin
--   files). Large loans, while safest in level, deteriorate fastest in RELATIVE terms
--   post-drift (1.4% -> 2.1%, +50%) off a low base — worth watching, not alarming.
-- RECOMMENDATION: price/risk-flag by small-amount + subprime, not by large amount.
-- ============================================================================

DECLARE as_of       DATE DEFAULT DATE '2025-04-15';
DECLARE drift_start DATE DEFAULT DATE '2024-07-01';

WITH banded AS (
  SELECT l.loan_id,
         NTILE(3) OVER (ORDER BY l.amount)                      AS amount_band,  -- 1=small 3=large
         IF(l.issue_date < drift_start, 'pre_drift', 'post_drift') AS era,
         DATE_ADD(l.issue_date, INTERVAL 3 MONTH)               AS d3
  FROM `momo_demo.loans` l
),
dpd3 AS (
  SELECT b.loan_id, b.amount_band, b.era,
         COALESCE(MAX(CASE WHEN r.due_date <= b.d3
                            AND (r.paid_date IS NULL OR r.paid_date > b.d3)
                           THEN DATE_DIFF(b.d3, r.due_date, DAY) END), 0) AS dpd_at_mob3
  FROM banded b
  LEFT JOIN `momo_demo.repayments` r USING (loan_id)
  WHERE b.d3 <= as_of                              -- seasoned to MOB3
  GROUP BY b.loan_id, b.amount_band, b.era
)
SELECT amount_band, era,
       COUNT(*)                                     AS loans,
       ROUND(AVG(IF(dpd_at_mob3 >= 30, 1, 0)), 3)   AS mob3_delinq_30plus
FROM dpd3
GROUP BY amount_band, era
ORDER BY amount_band, era;
