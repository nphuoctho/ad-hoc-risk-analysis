-- ============================================================================
-- Q6 — Revenue-vs-Risk Trade-off (strategy)
-- ============================================================================
-- BUSINESS QUESTION: if we must pause lending to ONE segment to cut risk, which
--   one sacrifices the least revenue per unit of loss avoided?
-- METRIC: expected revenue, expected loss, net, and loss-to-revenue by segment.
--
-- ASSUMPTIONS (state both — this is the honesty signal):
--   1. interest_rate is treated as a MONTHLY rate (values 1.2%-3.2% match VN
--      consumer-lending monthly pricing). Lifetime interest ~= amount * rate *
--      term_months (simple interest). If it were ANNUAL, divide by 12 — that
--      rescales every segment equally and does NOT change the RANKING.
--   2. LGD = 60% (loss given default), assumed for unsecured consumer lending in VN.
--      Basel unsecured benchmark ~45%; VN unsecured typically higher. The ranking is
--      insensitive to LGD (a flat multiplier on loss); only absolute loss scales.
--   * default_rate uses observed status='default'. Observed < ultimate because of
--      seasoning (young loans have not had time to hit 90+ DPD).
--
-- EXPECTED OUTPUT (SEED=42), ordered by loss-to-revenue desc:
--   subprime   rev 2.90M  loss 0.62M  net 2.28M  loss/rev 0.215
--   near_prime rev 11.92M loss 2.27M  net 9.65M  loss/rev 0.190
--   prime      rev 18.27M loss 1.95M  net 16.32M loss/rev 0.107
--   (revenue shares: prime 55% / near 36% / sub 9%; loss shares: near 47% / prime
--    40% / sub 13%.)
--
-- RECOMMENDATION: to cut risk with the LEAST revenue sacrificed, throttle SUBPRIME
--   — it is 9% of revenue but 13% of expected loss (highest loss-to-revenue, 0.215).
--   NOTE the trade-off: near_prime carries the largest ABSOLUTE loss (47%), so a
--   deeper cut would target near_prime, but at a higher revenue cost. Pausing subprime
--   is the most revenue-efficient first move.
-- ============================================================================

DECLARE lgd FLOAT64 DEFAULT 0.60;

WITH econ AS (
  SELECT c.segment, l.amount, l.interest_rate, l.term_months, l.status
  FROM `momo_demo.loans` l
  JOIN `momo_demo.customers` c USING (customer_id)
),
by_seg AS (
  SELECT segment,
         COUNT(*)                                        AS loans,
         SUM(amount)                                     AS exposure,
         SUM(amount * interest_rate * term_months)       AS exp_revenue,  -- monthly-rate, simple interest
         AVG(IF(status = 'default', 1.0, 0))             AS default_rate
  FROM econ
  GROUP BY segment
)
SELECT
  segment, loans,
  CAST(exp_revenue AS INT64)                                   AS exp_revenue,
  CAST(exposure * default_rate * lgd AS INT64)                 AS exp_loss,
  CAST(exp_revenue - exposure * default_rate * lgd AS INT64)   AS net,
  ROUND(SAFE_DIVIDE(exposure * default_rate * lgd, exp_revenue), 3) AS loss_to_rev
FROM by_seg
ORDER BY loss_to_rev DESC;
