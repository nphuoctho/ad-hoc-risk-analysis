-- ============================================================================
-- Q5 — Application-Score PSI Sanity Check (modeling support)
-- ============================================================================
-- BUSINESS QUESTION: has the app_score distribution drifted between older and
--   newer originations? What is the PSI? Recalibrate / retrain?
-- METRIC: Population Stability Index (PSI) of app_score, baseline (pre 2024-07-01)
--   vs recent (on/after 2024-07-01).
--   PSI = SUM_bin (recent% - base%) * LN(recent% / base%)
--   verdict: <0.10 stable | 0.10-0.25 monitor | >0.25 retrain
--
-- BINNING: fixed score edges, SAME for both periods (never NTILE each period
--   separately, and keep bins wide enough that none is empty — empty bin -> LN(0)
--   blows up PSI). Five bins below; all are populated in both periods.
--
-- EXPECTED OUTPUT (SEED=42):  PSI = 0.45  -> "retrain".
--   Distribution shifted DOWN: <600 share 0.9% -> 3.8%; 600-629 10% -> 27%;
--   >=690 12% -> 3%. A material downward shift in the underwriting score.
--
-- RECOMMENDATION: flag the modeling team — the score feeding underwriting has
--   materially drifted; schedule recalibration/retraining and re-check cut-offs.
-- LINK: this is the "analyst supports modeling" bullet — the input has drifted
--   (PSI 0.45) even though downstream MOB6 outcomes (Q2) have only partly moved,
--   i.e. score drift is a LEADING indicator not yet fully reflected in losses.
-- ============================================================================

DECLARE drift_start DATE DEFAULT DATE '2024-07-01';

WITH tagged AS (
  SELECT IF(issue_date < drift_start, 'base', 'recent') AS period,
         CASE WHEN app_score < 600 THEN '1_<600'
              WHEN app_score < 630 THEN '2_600-629'
              WHEN app_score < 660 THEN '3_630-659'
              WHEN app_score < 690 THEN '4_660-689'
              ELSE '5_>=690' END                        AS score_bin
  FROM `momo_demo.loans`
),
dist AS (
  SELECT period, score_bin,
         COUNT(*) AS n,
         SAFE_DIVIDE(COUNT(*), SUM(COUNT(*)) OVER (PARTITION BY period)) AS pct
  FROM tagged
  GROUP BY period, score_bin
),
joined AS (
  SELECT b.score_bin, b.pct AS base_pct, r.pct AS recent_pct
  FROM (SELECT * FROM dist WHERE period = 'base')   b
  JOIN (SELECT * FROM dist WHERE period = 'recent') r USING (score_bin)
)
SELECT
  ROUND(SUM((recent_pct - base_pct) * LN(recent_pct / base_pct)), 4) AS psi,
  CASE WHEN SUM((recent_pct - base_pct) * LN(recent_pct / base_pct)) < 0.10 THEN 'stable'
       WHEN SUM((recent_pct - base_pct) * LN(recent_pct / base_pct)) < 0.25 THEN 'monitor'
       ELSE 'retrain' END AS verdict
FROM joined;

-- For the chart: distribution by period x bin.
-- SELECT period, score_bin, n, ROUND(pct,4) AS pct FROM dist ORDER BY score_bin, period;
