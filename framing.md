# Framing: turning six vague questions into something measurable

The harder half of ad-hoc risk work is deciding what to measure when the question is loose, not writing the SQL once that is settled. This file records, for each of the six questions, how it was scoped: what the question actually asked, the metric I settled on, and the assumptions a stakeholder would need to agree with before trusting the answer.

A few things hold across all six. The portfolio is synthetic, 3,953 loans and 58,896 installments, across three risk segments (prime, near-prime, subprime). The observation date is 2025-04-15, and the application score is engineered to weaken after 2024-07-01. Every analysis is point-in-time: an installment counts as unpaid on a given date if it was never paid, or if it was paid only after that date. And there is one delinquency definition everywhere, 30 or more days past due. Customers here routinely pay a few days late, so a "one or more days late" rule would tag roughly 90% of the book and carry no signal; 30 days marks a genuinely missed cycle.

## Q1. Limit increase

The ask was whether we can raise limits for good customers, which leaves both "good" and "utilization" undefined, and these are installment loans rather than a revolving line. I read it as: among customers who pay on time, which combinations of segment and utilization have low bad rates and are therefore safe to extend. The metric is a customer-level 30+ bad rate, split by segment and by utilization bucket. A good payer is one whose worst loan is under 30 days past due at the cut-off; utilization is total exposure over the credit limit, which can run above 100% because a customer holds several loans; and the figures are rolled up to the customer, not the loan. The thing to flag is that this is exposure against limit, not revolving usage, and about half the book already sits at or above 100%.

## Q2. Vintage drift

"Getting worse" has no horizon, and recent cohorts are younger, so a naive comparison would just show that newer loans have had less time to go bad. I fixed the age instead: at six months on book, are newer cohorts more delinquent, and in which segment. The metric is the 30+ rate measured at each loan's own six-month mark, counting only loans old enough to have reached it. Fixing the age removes the seasoning bias, and the cleaner read is loans written before 2024-07-01 against those after. Because monthly cohorts are small, the before-and-after cut is what to trust, not single months.

## Q3. Roll rate

Read literally, "1 to 30 days late moving to 60-plus in 30 days" is a two-step move, so I reframed it. Of accounts that are 1 to 30 days late, what share roll forward to a worse bucket and what share cure back to current over the next 30 days, and which segment rolls most. The metric is the bucket transition between two snapshots 30 days apart, 2025-03-15 and 2025-04-15. I report both the roll-forward and the cure rather than a single jump to 60-plus. The caveat is that there is no collection-action data, so this is observed roll rather than roll net of collections effort, and past 31 days the synthetic book essentially never cures.

## Q4. Amount band risk

"Worst" or "fastest deteriorating" could mean the level of risk or the trend, and the bands were not defined. I held the age fixed at three months on book and asked which third of loans by amount is most delinquent, and whether any band is worsening after the drift date. The metric is the 30+ rate at three months on book, by amount tercile and by era. The bands are terciles on loan amount, and fixing the age keeps the comparison fair. The finding worth flagging is that small loans are the riskiest, which is the opposite of the usual "big loan equals adverse selection" intuition; here a small amount mostly proxies for a subprime, thin-file borrower.

## Q5. Application-score PSI

The baseline, the number of bins, and the threshold were all unstated. I framed it as whether the score's distribution is stable between older and newer loans, measured with a population stability index over fixed score bins that are the same in both periods, read against the standard thresholds of 0.10 and 0.25. The bins are kept wide enough that none is empty, since an empty bin sends the log term to infinity, and the baseline is everything before 2024-07-01.

## Q6. Revenue versus risk

The revenue and loss formulas, the loss-given-default, and the rate convention were all left open. I framed it as which segment, if paused, gives up the least revenue for the most loss avoided, and computed expected revenue, expected loss, net, and the loss-to-revenue ratio by segment. The assumptions are stated up front: the interest rate is read as monthly with simple interest, which does not change the ranking; loss-given-default is assumed at 60%, and the ranking is insensitive to that figure; and default is the observed status, which sits below the eventual rate because of seasoning.

## Assumptions a stakeholder should sign off

1. 30 or more days past due as the single delinquency line, as opposed to 90-plus for a "default" definition.
2. Loss-given-default of 60% for the revenue and risk math.
3. The interest rate read as a monthly figure.
4. Small monthly cohorts, so the results are directional and not significance-tested at the month level.
