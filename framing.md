# Framing — turning 6 ambiguous asks into answerable analyses

> The hard part of ad-hoc risk work is not the SQL — it is deciding *what* to
> measure when the question is vague. This file records, for each of the six
> questions, how it was scoped: the metric, the cohort, and the assumptions that
> a stakeholder must agree with before trusting the answer.

**Shared context.** Synthetic portfolio, 3,953 loans / 58,896 installments, three
risk segments (prime / near_prime / subprime). Observation cut-off `as_of =
2025-04-15`. App-score quality is engineered to drop after `2024-07-01`. Every
analysis is **point-in-time**: an installment counts as unpaid at a date if it is
never paid *or* paid after that date.

**One delinquency definition, used everywhere: 30+ DPD.** Good payers here pay a
few days late every month, so a "1+ DPD" rule labels ~90% of the book delinquent —
noise. 30+ DPD = a genuinely missed cycle.

---

### Q1 — Limit increase
- **Ambiguous because:** "good customer" and "utilization" are undefined; these are
  installment loans, not a revolving line.
- **Reframe:** among *good payers*, which segment × utilization cells have low bad
  rates (safe to extend) vs high (already over-levered)?
- **Metric:** customer-level 30+ DPD bad rate, by segment × utilization bucket.
- **Key choices:** *good payer* = worst loan DPD < 30 at as_of; *utilization* =
  total exposure / credit_limit (exposure-to-limit, can exceed 100%); rolled to the
  **customer** (a customer holds several loans).
- **Caveat:** utilization here is not revolving usage; ~50% of customers already sit
  at ≥100% exposure.

### Q2 — Vintage drift
- **Ambiguous because:** "getting worse" has no horizon; recent cohorts are younger.
- **Reframe:** at a **fixed age (MOB6)**, are newer origination cohorts more
  delinquent, and in which segment?
- **Metric:** 30+ DPD at each loan's own issue+6mo date; only loans seasoned to MOB6.
- **Key choices:** fix MOB to kill seasoning bias; compare pre/post `2024-07-01`.
- **Caveat:** monthly cohorts are small (n=50–190) → read the era cut, not single
  months.

### Q3 — Roll rate
- **Ambiguous because:** "1-30 → 60+ in 30 days" is mechanically a 2-step move.
- **Reframe:** of accounts at 1-30 DPD, what share **roll forward** (→31+) vs **cure**
  (→0) over the next 30 days, and which segment rolls most?
- **Metric:** bucket transition between two snapshots 30 days apart (T0=2025-03-15,
  T1=2025-04-15).
- **Key choices:** report roll-forward + cure, not a literal "→60+".
- **Caveat:** no collection-action data → this is *observed* roll, not roll net of
  collections effort; past 31+ the synthetic book shows ~0% cure.

### Q4 — Amount band risk
- **Ambiguous because:** "worst / fastest deteriorating" — level or trend? bands how?
- **Reframe:** at a **fixed age (MOB3)**, which amount tercile is most delinquent, and
  is any band deteriorating post-drift?
- **Metric:** 30+ DPD at issue+3mo, by amount tercile × era.
- **Key choices:** NTILE(3) on amount; fix MOB so the comparison is age-controlled.
- **Finding worth flagging:** small loans are riskiest — *opposite* of the intuitive
  "big loan = adverse selection". Small amount proxies subprime/thin-file borrowers.

### Q5 — App-score PSI
- **Ambiguous because:** which baseline? how many bins? what threshold?
- **Reframe:** is the underwriting score's distribution stable between pre- and
  post-drift originations?
- **Metric:** PSI with fixed score bins (same edges both periods), thresholds
  <0.10 / 0.10–0.25 / >0.25.
- **Key choices:** wide fixed bins so none is empty (empty bin → LN(0) blow-up);
  baseline = pre `2024-07-01`.

### Q6 — Revenue vs risk
- **Ambiguous because:** revenue/loss formulas, LGD, and rate convention are unstated.
- **Reframe:** which segment, if paused, sacrifices the least revenue per unit of
  loss avoided?
- **Metric:** expected revenue, expected loss, net, loss-to-revenue by segment.
- **Key choices (stated):** interest_rate = monthly, simple interest (rate convention
  does not change the ranking); LGD = 60% assumed (ranking insensitive to LGD);
  observed default (< ultimate, by seasoning).

---

## Open assumptions a real stakeholder should sign off
1. 30+ DPD as the single delinquency line (vs 90+ for "default").
2. LGD = 60% for the revenue/risk math.
3. interest_rate read as monthly.
4. Small monthly cohorts → directional, not significance-tested at the month level.
