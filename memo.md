# Consumer Credit Portfolio: Ad-hoc Risk Readout

To: Risk Policy and Collections leadership. From: Credit Risk Analytics.

Figures are as of 2025-04-15, on a synthetic consumer book of 3,953 loans. Throughout this memo, a loan is called delinquent once it is 30 or more days past due.

## Summary

The application score we underwrite on has drifted. Its population stability index between older and newer loans is 0.45, well past the 0.25 mark where a model is normally retrained, and that is the one finding that needs action this quarter. Set against it, there is room to grow safely: prime and near-prime customers who pay on time and stay under 60% of their limit run bad rates of only 2.5% to 3.8%. The main caveat is that all of this rests on a single synthetic snapshot with small monthly cohorts, so the segment and era cuts hold up while individual months do not.

## Background

This covers six questions that came up across limit policy, underwriting, collections, and segment strategy, all answered on one point-in-time cut of the book. The snapshots carry no look-ahead: a payment made after a given date is not treated as paid on that date. A single delinquency definition, 30 or more days past due, is used everywhere so the numbers stay comparable.

## Key findings

The score drift is the headline. Between loans written before and after July 2024, the application-score PSI is 0.45, and anything above 0.25 calls for a retrain. The newer book carries more low scores: the share below 600 rose from about 1% to nearly 4%.

There is real headroom on limits, and it tracks utilization. The bad rate climbs with how much of their limit a customer already uses. Prime customers below 60% utilization sit at 2.5% to 3.8%, while those already at or above their full limit run 5% to 16%. About half the book already carries exposure above its stated limit, which is worth watching in its own right.

The riskiest loans are the small ones, not the large ones. Measured at a common age of three months on book, the smallest third of loans are 30+ delinquent at 5.2%, against 1.7% for the largest third. That runs against the usual assumption that big loans drive losses. Here a small loan is mostly a stand-in for a subprime, thin-file borrower.

Where a delinquent loan goes next depends on the segment. Of accounts that are 1 to 30 days late, 38% cure within a month and 10% get worse. Subprime accounts roll into deeper delinquency about three times as often as prime, 14.7% against 4.9%.

On the economics, subprime is the segment to throttle first. It brings in 9% of expected revenue but carries 13% of expected loss, the worst loss-to-revenue ratio of the three at 0.21.

![Application score distribution, older versus newer loans](docs/charts/chart-q5-score-psi.png)

## Recommendations

1. Recalibrate the application score (owner: Scorecard and Modeling). A PSI of 0.45 means the cut-offs are stale. The downstream loss has only partly caught up, so there is still time to act before it does.
2. Extend limits selectively (owner: Risk Policy). Raise limits for the roughly 366 prime and near-prime customers who pay on time and sit under 60% utilization, where the bad rate is 8% or less. Hold the line on anyone already at or above their limit, and on all subprime.
3. Re-sequence collections by roll risk (owner: Collections). Put subprime and near-prime accounts that are 1 to 30 days late at the front of the queue. They account for most of the forward roll, so the same effort keeps more accounts from reaching 31 days and beyond.

![Roll-forward rate from 1 to 30 days late, by segment](docs/charts/chart-q3-rollrate-segment.png)

## Method and assumptions

The book is synthetic, 3,953 loans. Expected revenue is the loan amount times the monthly rate times the term; expected loss is exposure times the default rate times a loss-given-default of 60%, which is assumed. Vintage and loan-size comparisons are taken at a fixed loan age so seasoning does not distort them. Default here means the observed status, which sits below the eventual rate because younger loans have not had time to mature.

## Limitations

The data is synthetic, and both the loss-given-default and the reading of the interest rate as monthly are assumptions, though neither changes the ranking across segments. Monthly cohorts are small, between 50 and 190 loans, so a single month is noisy and the conclusions lean on segment and era cuts. There is no collection-action data, so the roll rates are what was observed rather than what collections effort changed. The subprime vintage-drift result is not conclusive: with only 91 post-drift subprime loans, it sits inside the noise.

Appendix: the full SQL for all six questions, the five charts, and the steps to reproduce are in the repository.
