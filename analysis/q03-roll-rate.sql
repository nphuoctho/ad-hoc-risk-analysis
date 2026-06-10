-- ============================================================================
-- Q3 — Roll Rate (collections)
-- ============================================================================
-- BUSINESS QUESTION: of accounts now 1-30 DPD, what share worsen over the next
--   30 days? Who rolls most? Who should collections prioritise?
-- METRIC: bucket transition between two month-end snapshots 30 days apart.
--
-- REFRAME (say this out loud — it is the point of the question):
--   one 30-day step from "1-30" mechanically rolls to "31-60", NOT straight to
--   "60+". So we report the ROLL-FORWARD rate (1-30 -> 31-60 or worse) and the
--   CURE rate (1-30 -> 0), which is what collections actually steers.
--
-- SNAPSHOTS: T0 = 2025-03-15, T1 = 2025-04-15.
-- POINT-IN-TIME is critical here: at T0 an installment paid AFTER T0 must count
--   as unpaid (it had not happened yet). Without that clause, late-then-cured
--   payers vanish from T0 and every delinquent bucket rolls forward 100%.
--
-- EXPECTED OUTPUT (SEED=42):
--   start_bucket   n     roll_forward   cure
--   0           ~3413   0.00           0.95   (5% new inflow into delinquency / 30d)
--   1-30        ~359    0.10           0.38   (52% stay 1-30)
--   31-60       ~22     1.00           0.00
--   60+         ~159    1.00           0.00   (no cures past 31+ — see LIMITATION)
--   Roll-forward from 1-30 by segment: subprime 0.147 > near_prime 0.128 > prime 0.049.
--
-- RECOMMENDATION: collections should prioritise SUBPRIME and NEAR_PRIME 1-30
--   accounts — they roll forward ~3x more often than prime.
-- LIMITATION (put in memo): once 31+, this synthetic book shows ~0% cure, and there
--   is NO collection-action table, so we measure OBSERVED roll, not roll net of
--   collection effort. Treat absolute roll levels as directional.
-- ============================================================================

DECLARE t0 DATE DEFAULT DATE '2025-03-15';
DECLARE t1 DATE DEFAULT DATE '2025-04-15';

-- DPD bucket per loan at a given date. Reused for both snapshots.
-- (BigQuery has no parameterised inline view; we repeat the CTE for t0 and t1.)
WITH dpd_t0 AS (
  SELECT l.loan_id, c.segment,
         COALESCE(MAX(CASE WHEN r.due_date <= t0
                            AND (r.paid_date IS NULL OR r.paid_date > t0)
                           THEN DATE_DIFF(t0, r.due_date, DAY) END), 0) AS dpd
  FROM `momo_demo.loans` l
  JOIN `momo_demo.customers` c USING (customer_id)
  LEFT JOIN `momo_demo.repayments` r ON r.loan_id = l.loan_id
  GROUP BY l.loan_id, c.segment
),
dpd_t1 AS (
  SELECT l.loan_id,
         COALESCE(MAX(CASE WHEN r.due_date <= t1
                            AND (r.paid_date IS NULL OR r.paid_date > t1)
                           THEN DATE_DIFF(t1, r.due_date, DAY) END), 0) AS dpd
  FROM `momo_demo.loans` l
  LEFT JOIN `momo_demo.repayments` r ON r.loan_id = l.loan_id
  GROUP BY l.loan_id
),
t0b AS (
  SELECT loan_id, segment,
    CASE WHEN dpd = 0 THEN '0' WHEN dpd BETWEEN 1 AND 30 THEN '1-30'
         WHEN dpd BETWEEN 31 AND 60 THEN '31-60' ELSE '60+' END AS b0
  FROM dpd_t0
),
t1b AS (
  SELECT loan_id,
    CASE WHEN dpd = 0 THEN '0' WHEN dpd BETWEEN 1 AND 30 THEN '1-30'
         WHEN dpd BETWEEN 31 AND 60 THEN '31-60' ELSE '60+' END AS b1
  FROM dpd_t1
)
-- Transition summary by starting bucket.
SELECT t0b.b0 AS start_bucket,
       COUNT(*) AS n_start,
       ROUND(SAFE_DIVIDE(COUNTIF(t1b.b1 IN ('31-60','60+')), COUNT(*)), 3) AS roll_forward_rate,
       ROUND(SAFE_DIVIDE(COUNTIF(t1b.b1 = '0'),             COUNT(*)), 3) AS cure_rate
FROM t0b JOIN t1b USING (loan_id)
GROUP BY start_bucket
ORDER BY start_bucket;

-- Who to prioritise: roll-forward from 1-30 by segment.
-- (run separately — same two CTEs, then:)
-- SELECT t0b.segment, COUNT(*) AS n_in_1_30,
--        ROUND(SAFE_DIVIDE(COUNTIF(t1b.b1 IN ('31-60','60+')), COUNT(*)), 3) AS roll_forward_rate
-- FROM t0b JOIN t1b USING (loan_id)
-- WHERE t0b.b0 = '1-30'
-- GROUP BY segment ORDER BY roll_forward_rate DESC;
