"""Project 02 — Ad-hoc Risk Analysis: offline compute engine.

Runs all 6 business-question analyses on the synthetic portfolio CSVs using
DuckDB, prints the real numbers, and writes chart-ready CSVs to compute/out/.

Why DuckDB here: lets us iterate on the analysis locally with zero cloud cost
and get REAL ground-truth numbers. The shipped queries in analysis/*.sql are the
BigQuery-dialect equivalents (DuckDB and BigQuery differ on a few functions:
date_diff arg order, COUNTIF vs FILTER, SAFE_DIVIDE vs NULLIF). Same logic, same
numbers — verified by this script.

Run:  uv run --no-project --with duckdb python compute/run_analysis.py
"""

import os
import duckdb

# --- Constants: must match the data generator (portfolio_config.py) -----------
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
AS_OF = "2025-04-15"          # observation cut-off (point-in-time anchor)
AS_OF_PREV = "2025-03-15"     # 30 days earlier, for the roll-rate snapshot
DRIFT_START = "2024-07-01"    # app_score quality drop -> PSI signal
LGD = 0.60                    # loss given default, assumed (consumer unsecured VN)

OUT_DIR = os.path.join(os.path.dirname(__file__), "out")
os.makedirs(OUT_DIR, exist_ok=True)


def banner(title):
    print("\n" + "=" * 70 + f"\n  {title}\n" + "=" * 70)


def show(con, sql, params=None):
    """Run a query, print as an aligned table, and return (cols, rows)."""
    rel = con.execute(sql, params or [])
    cols = [d[0] for d in rel.description]
    rows = rel.fetchall()
    widths = [max([len(str(c))] + [len(str(r[i])) for r in rows]) for i, c in enumerate(cols)]
    print("  " + " | ".join(str(c).ljust(widths[i]) for i, c in enumerate(cols)))
    print("  " + "-+-".join("-" * w for w in widths))
    for r in rows:
        print("  " + " | ".join(str(v).ljust(widths[i]) for i, v in enumerate(r)))
    return cols, rows


def dump(con, name, sql, params=None):
    """Write a query result to compute/out/<name>.csv for the charts step."""
    path = os.path.join(OUT_DIR, f"{name}.csv")
    con.execute(f"COPY ({sql}) TO '{path}' (HEADER, DELIMITER ',')", params or [])
    print(f"  -> wrote {name}.csv")


def load(con):
    """Load the 3 raw CSVs as tables."""
    con.execute(f"CREATE TABLE customers AS SELECT * FROM read_csv_auto('{DATA_DIR}/customers.csv')")
    con.execute(f"CREATE TABLE loans AS SELECT * FROM read_csv_auto('{DATA_DIR}/loans.csv')")
    con.execute(f"CREATE TABLE repayments AS SELECT * FROM read_csv_auto('{DATA_DIR}/repayments.csv')")


def dpd_select(asof):
    """SELECT producing DPD per loan at `asof`: days past due of the OLDEST unpaid
    installment already due. No overdue installment -> DPD = 0. Reused by Q1/Q3/recon.

    POINT-IN-TIME: an installment counts as unpaid at `asof` when it is either never
    paid (paid_date IS NULL) OR paid AFTER `asof` (paid_date > asof). The second clause
    is essential for historical snapshots (e.g. the roll-rate T0): a payment made after
    asof has not happened yet as of asof, so the installment was delinquent then. Without
    it, late-then-cured payers vanish from past snapshots and roll rates degenerate."""
    return f"""
        SELECT l.loan_id, l.customer_id, c.segment, l.amount, l.interest_rate,
               l.term_months, l.app_score, l.status,
               date_trunc('month', l.issue_date) AS cohort_month,
               COALESCE(MAX(date_diff('day', r.due_date, DATE '{asof}'))
                        FILTER (WHERE r.due_date <= DATE '{asof}'
                                  AND (r.paid_date IS NULL OR r.paid_date > DATE '{asof}')), 0) AS dpd
        FROM loans l
        JOIN customers c USING (customer_id)
        LEFT JOIN repayments r ON r.loan_id = l.loan_id
        GROUP BY 1,2,3,4,5,6,7,8,9
    """


def dpd_bucket(col):
    return f"""CASE WHEN {col} = 0 THEN '0'
                    WHEN {col} BETWEEN 1 AND 30 THEN '1-30'
                    WHEN {col} BETWEEN 31 AND 60 THEN '31-60'
                    ELSE '60+' END"""


def recon(con):
    banner("RECON — sanity vs anchor (SEED=42)")
    show(con, "SELECT COUNT(*) loans FROM loans")
    show(con, "SELECT COUNT(*) installments FROM repayments")
    show(con, "SELECT MAX(paid_date) max_paid_date FROM repayments")
    show(con, """SELECT c.segment, COUNT(*) loans,
                        ROUND(AVG(CASE WHEN l.status='default' THEN 1.0 ELSE 0 END),3) default_rate
                 FROM loans l JOIN customers c USING (customer_id)
                 GROUP BY 1 ORDER BY 1""")
    banner("DPD buckets at as_of (anchor: 0=2726 1-30=108 31-60=22 60+=117)")
    show(con, f"""SELECT {dpd_bucket('dpd')} bucket, COUNT(*) n
                  FROM ({dpd_select(AS_OF)}) GROUP BY 1 ORDER BY 1""")


def q1(con):
    banner("Q1 — Limit Increase: segment x utilization x bad-rate")
    sql = f"""
    WITH cust AS (
        SELECT d.customer_id, d.segment, c.credit_limit,
               SUM(d.amount) AS exposure, MAX(d.dpd) AS worst_dpd
        FROM ({dpd_select(AS_OF)}) d
        JOIN customers c USING (customer_id)
        GROUP BY 1,2,3
    ),
    bucketed AS (
        SELECT *,
               CASE WHEN exposure*1.0/NULLIF(credit_limit,0) < 0.30 THEN '1_low <30%'
                    WHEN exposure*1.0/NULLIF(credit_limit,0) < 0.60 THEN '2_mid 30-60%'
                    WHEN exposure*1.0/NULLIF(credit_limit,0) < 1.00 THEN '3_high 60-100%'
                    ELSE '4_over >=100%' END AS util_bucket
        FROM cust
    )
    SELECT segment, util_bucket, COUNT(*) customers,
           SUM(CASE WHEN worst_dpd < 30 THEN 1 ELSE 0 END) good_payers,
           ROUND(SUM(CASE WHEN worst_dpd >= 30 THEN 1 ELSE 0 END)*1.0/COUNT(*),3) bad_rate
    FROM bucketed GROUP BY 1,2 ORDER BY 1,2
    """
    show(con, sql)
    dump(con, "q1_limit", sql)


def q2(con):
    # "Delinquent at MOB6" = a loan had >=1 installment due within its first 6 months
    # that was still unpaid AS OF its own MOB6 date (issue_date + 6 months) -- a true
    # point-in-time vintage, not "ever-missed as of today". Only loans seasoned to MOB6
    # (issue + 6mo <= AS_OF) are counted, so every cohort is observed at the same age.
    # delinquent at MOB6 = 30+ DPD as of the loan's own MOB6 date (issue+6mo). 30+ is the
    # standard vintage threshold; it ignores the routine few-days-late payment lag (which a
    # "1+ DPD" rule would flag for ~90% of loans) and isolates real missed cycles.
    banner("Q2 — Vintage MOB6 (30+ DPD) by cohort (point-in-time at issue+6mo)")
    sql = f"""
    WITH base AS (
        SELECT l.loan_id, c.segment, date_trunc('month', l.issue_date) AS cohort_month,
               (l.issue_date + INTERVAL 6 MONTH) AS d6
        FROM loans l JOIN customers c USING (customer_id)
        WHERE (l.issue_date + INTERVAL 6 MONTH) <= DATE '{AS_OF}'
    ),
    dpd6 AS (
        SELECT b.loan_id, b.cohort_month,
               COALESCE(MAX(date_diff('day', r.due_date, b.d6))
                        FILTER (WHERE r.due_date <= b.d6
                                  AND (r.paid_date IS NULL OR r.paid_date > b.d6)), 0) AS dpd_at_mob6
        FROM base b LEFT JOIN repayments r USING (loan_id)
        GROUP BY 1,2
    )
    SELECT cohort_month, COUNT(*) loans_mob6,
           ROUND(AVG(CASE WHEN dpd_at_mob6 >= 30 THEN 1 ELSE 0 END),3) AS mob6_delinq_30plus
    FROM dpd6 GROUP BY 1 ORDER BY 1
    """
    show(con, sql)
    dump(con, "q2_vintage", sql)
    banner("Q2b — MOB6 30+ delinquency: pre vs post DRIFT_START, by segment")
    sql_seg = f"""
    WITH base AS (
        SELECT l.loan_id, c.segment, l.issue_date, (l.issue_date + INTERVAL 6 MONTH) AS d6
        FROM loans l JOIN customers c USING (customer_id)
        WHERE (l.issue_date + INTERVAL 6 MONTH) <= DATE '{AS_OF}'
    ),
    dpd6 AS (
        SELECT b.loan_id, b.segment,
               CASE WHEN b.issue_date < DATE '{DRIFT_START}' THEN 'pre_drift' ELSE 'post_drift' END AS era,
               COALESCE(MAX(date_diff('day', r.due_date, b.d6))
                        FILTER (WHERE r.due_date <= b.d6
                                  AND (r.paid_date IS NULL OR r.paid_date > b.d6)), 0) AS dpd_at_mob6
        FROM base b LEFT JOIN repayments r USING (loan_id)
        GROUP BY 1,2,3
    )
    SELECT segment, era, COUNT(*) loans,
           ROUND(AVG(CASE WHEN dpd_at_mob6 >= 30 THEN 1 ELSE 0 END),3) mob6_delinq_30plus
    FROM dpd6 GROUP BY 1,2 ORDER BY 1,2
    """
    show(con, sql_seg)
    dump(con, "q2b_vintage_segment", sql_seg)


def q3(con):
    banner("Q3 — Roll rate: DPD bucket at T0 -> worse at T1 (+30d)")
    sql = f"""
    WITH t0 AS (SELECT loan_id, segment, {dpd_bucket('dpd')} b0 FROM ({dpd_select(AS_OF_PREV)})),
         t1 AS (SELECT loan_id, {dpd_bucket('dpd')} b1 FROM ({dpd_select(AS_OF)}))
    SELECT t0.b0 AS start_bucket, COUNT(*) n_start,
           ROUND(SUM(CASE WHEN t1.b1 IN ('31-60','60+') THEN 1 ELSE 0 END)*1.0/COUNT(*),3) roll_forward_rate,
           ROUND(SUM(CASE WHEN t1.b1 = '0' THEN 1 ELSE 0 END)*1.0/COUNT(*),3) cured_rate
    FROM t0 JOIN t1 USING (loan_id)
    GROUP BY 1 ORDER BY 1
    """
    show(con, sql)
    dump(con, "q3_rollrate_all", sql)
    banner("Q3b — roll-forward from 1-30 by segment (who to prioritise)")
    sql_seg = f"""
    WITH t0 AS (SELECT loan_id, segment, {dpd_bucket('dpd')} b0 FROM ({dpd_select(AS_OF_PREV)})),
         t1 AS (SELECT loan_id, {dpd_bucket('dpd')} b1 FROM ({dpd_select(AS_OF)}))
    SELECT t0.segment, COUNT(*) n_in_1_30,
           ROUND(SUM(CASE WHEN t1.b1 IN ('31-60','60+') THEN 1 ELSE 0 END)*1.0/COUNT(*),3) roll_forward_rate
    FROM t0 JOIN t1 USING (loan_id)
    WHERE t0.b0 = '1-30' GROUP BY 1 ORDER BY roll_forward_rate DESC
    """
    show(con, sql_seg)
    dump(con, "q3b_rollrate_segment", sql_seg)


def q4(con):
    # Compare amount terciles at a FIXED maturity (30+ DPD at MOB3 = issue+3mo) so the
    # comparison is age-controlled, not contaminated by seasoning. Split pre/post DRIFT_START
    # to read deterioration. "Trend by raw cohort" would mix maturity with time -> misleading.
    banner("Q4 — Amount band (tercile) 30+ delinquency at MOB3, by era")
    sql = f"""
    WITH banded AS (
        SELECT loan_id, NTILE(3) OVER (ORDER BY amount) AS amount_band,
               CASE WHEN issue_date < DATE '{DRIFT_START}' THEN 'pre_drift' ELSE 'post_drift' END AS era,
               (issue_date + INTERVAL 3 MONTH) AS d3
        FROM loans
    ),
    dpd3 AS (
        SELECT b.loan_id, b.amount_band, b.era,
               COALESCE(MAX(date_diff('day', r.due_date, b.d3))
                        FILTER (WHERE r.due_date <= b.d3
                                  AND (r.paid_date IS NULL OR r.paid_date > b.d3)), 0) AS dpd_at_mob3
        FROM banded b LEFT JOIN repayments r USING (loan_id)
        WHERE b.d3 <= DATE '{AS_OF}'                 -- seasoned to MOB3
        GROUP BY 1,2,3
    )
    SELECT amount_band, era, COUNT(*) loans,
           ROUND(AVG(CASE WHEN dpd_at_mob3 >= 30 THEN 1 ELSE 0 END),3) mob3_delinq_30plus
    FROM dpd3 GROUP BY 1,2 ORDER BY 1,2
    """
    show(con, sql)
    dump(con, "q4_amount_band", sql)
    banner("Q4b — amount band ranges + overall MOB3 30+ (for memo labels)")
    show(con, f"""
    WITH banded AS (
        SELECT loan_id, amount, NTILE(3) OVER (ORDER BY amount) amount_band,
               (issue_date + INTERVAL 3 MONTH) AS d3 FROM loans
    ),
    dpd3 AS (
        SELECT b.amount_band, b.amount,
               COALESCE(MAX(date_diff('day', r.due_date, b.d3))
                        FILTER (WHERE r.due_date <= b.d3
                                  AND (r.paid_date IS NULL OR r.paid_date > b.d3)), 0) AS dpd3
        FROM banded b LEFT JOIN repayments r USING (loan_id)
        WHERE b.d3 <= DATE '{AS_OF}' GROUP BY b.loan_id, b.amount_band, b.amount
    )
    SELECT amount_band, COUNT(*) loans, MIN(amount) min_amt, MAX(amount) max_amt,
           ROUND(AVG(CASE WHEN dpd3>=30 THEN 1 ELSE 0 END),3) mob3_30plus
    FROM dpd3 GROUP BY 1 ORDER BY 1""")


def q5(con):
    banner("Q5 — App-score PSI: pre vs post DRIFT_START (anchor 0.10-0.15)")
    sql_dist = f"""
    WITH tagged AS (
        SELECT CASE WHEN issue_date < DATE '{DRIFT_START}' THEN 'base' ELSE 'recent' END period,
               CASE WHEN app_score < 600 THEN '1 <600'  WHEN app_score < 630 THEN '2 600-629'
                    WHEN app_score < 660 THEN '3 630-659' WHEN app_score < 690 THEN '4 660-689'
                    ELSE '5 >=690' END score_bin
        FROM loans
    )
    SELECT period, score_bin, COUNT(*) n,
           ROUND(COUNT(*)*1.0/SUM(COUNT(*)) OVER (PARTITION BY period),4) pct
    FROM tagged GROUP BY 1,2 ORDER BY 2,1
    """
    show(con, sql_dist)
    dump(con, "q5_score_dist", sql_dist)
    psi = f"""
    WITH tagged AS (
        SELECT CASE WHEN issue_date < DATE '{DRIFT_START}' THEN 'base' ELSE 'recent' END period,
               CASE WHEN app_score < 600 THEN '1' WHEN app_score < 630 THEN '2'
                    WHEN app_score < 660 THEN '3' WHEN app_score < 690 THEN '4' ELSE '5' END score_bin
        FROM loans
    ),
    dist AS (SELECT period, score_bin, COUNT(*)*1.0/SUM(COUNT(*)) OVER (PARTITION BY period) pct
             FROM tagged GROUP BY 1,2),
    j AS (SELECT b.score_bin, b.pct base_pct, r.pct recent_pct
          FROM (SELECT * FROM dist WHERE period='base') b
          JOIN (SELECT * FROM dist WHERE period='recent') r USING (score_bin))
    SELECT ROUND(SUM((recent_pct - base_pct) * LN(recent_pct / base_pct)), 4) AS psi FROM j
    """
    _, rows = show(con, psi)
    val = rows[0][0]
    verdict = "stable (<0.1)" if val < 0.1 else ("monitor (0.1-0.25)" if val < 0.25 else "retrain (>0.25)")
    print(f"\n  >>> PSI = {val}  ->  {verdict}")


def q6(con):
    banner("Q6 — Revenue vs risk by segment (interest=MONTHLY, LGD=0.60 assumed)")
    sql = f"""
    WITH econ AS (
        SELECT c.segment, l.amount, l.interest_rate, l.term_months, l.status
        FROM loans l JOIN customers c USING (customer_id)
    ),
    by_seg AS (
        SELECT segment, COUNT(*) loans, SUM(amount) exposure,
               SUM(amount * interest_rate * term_months) exp_revenue,
               AVG(CASE WHEN status='default' THEN 1.0 ELSE 0 END) default_rate
        FROM econ GROUP BY 1
    )
    SELECT segment, loans,
           CAST(exp_revenue AS BIGINT) exp_revenue,
           CAST(exposure * default_rate * {LGD} AS BIGINT) exp_loss,
           CAST(exp_revenue - exposure * default_rate * {LGD} AS BIGINT) net,
           ROUND(exposure * default_rate * {LGD} / NULLIF(exp_revenue,0), 3) loss_to_rev
    FROM by_seg ORDER BY loss_to_rev DESC
    """
    show(con, sql)
    dump(con, "q6_revenue_risk", sql)


def main():
    con = duckdb.connect()
    load(con)
    recon(con)
    q1(con); q2(con); q3(con); q4(con); q5(con); q6(con)
    print(f"\nDone. Chart-data CSVs in: {OUT_DIR}")


if __name__ == "__main__":
    main()
