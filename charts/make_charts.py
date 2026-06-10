"""Build the 5 memo charts from the computed CSVs in compute/out/.

Run:  uv run --no-project --with pandas --with matplotlib python charts/make_charts.py
Outputs PNGs to docs/charts/ and an alt-text file docs/charts/alt-text.md.
"""

import os
import pandas as pd
from plot_helpers import styled_ax, save, SEGMENT_COLORS, MUTE, ACCENT

OUT = os.path.join(os.path.dirname(__file__), "..", "compute", "out")
SEG_ORDER = ["prime", "near_prime", "subprime"]
alt = []


def read(name):
    return pd.read_csv(os.path.join(OUT, f"{name}.csv"))


def chart_q1():
    df = read("q1_limit")
    buckets = sorted(df["util_bucket"].unique())          # 4 utilization buckets
    x = range(len(buckets)); w = 0.26
    fig, ax = styled_ax(
        "Bad rate climbs with utilization — prime good-payers under 60% are safe to extend",
        "Customer 30+ DPD bad rate, by segment x exposure-to-limit  ·  as_of 2025-04-15")
    for i, seg in enumerate(SEG_ORDER):
        sub = df[df.segment == seg].set_index("util_bucket").reindex(buckets)
        ax.bar([xi + (i - 1) * w for xi in x], sub["bad_rate"], w,
               label=seg, color=SEGMENT_COLORS[seg])
    ax.set_xticks(list(x)); ax.set_xticklabels([b.split("_")[1] for b in buckets])
    ax.set_ylabel("30+ DPD bad rate"); ax.legend(frameon=False, fontsize=8)
    save(fig, "chart-q1-limit-utilization")
    alt.append(("chart-q1-limit-utilization",
                "Grouped bars of 30+ DPD bad rate by segment and utilization bucket; "
                "bad rate rises with utilization and is lowest for prime customers under 60%."))


def chart_q3():
    df = read("q3b_rollrate_segment").set_index("segment").reindex(SEG_ORDER)
    fig, ax = styled_ax(
        "Subprime 1-30 accounts roll forward 3x more than prime — collections priority",
        "Share of 1-30 DPD loans worsening to 31+ over 30 days, by segment")
    colors = [SEGMENT_COLORS[s] for s in df.index]
    bars = ax.bar(df.index, df["roll_forward_rate"], color=colors, width=0.55)
    for b, v in zip(bars, df["roll_forward_rate"]):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.004, f"{v:.0%}", ha="center", fontsize=9)
    ax.set_ylabel("roll-forward rate (1-30 -> 31+)"); ax.set_ylim(0, max(df["roll_forward_rate"]) * 1.25)
    save(fig, "chart-q3-rollrate-segment")
    alt.append(("chart-q3-rollrate-segment",
                "Bar chart of 30-day roll-forward rate from the 1-30 DPD bucket by segment; "
                "subprime ~15%, near_prime ~13%, prime ~5%."))


def chart_q4():
    df = read("q4_amount_band")
    bands = {1: "small\n1.2k-18k", 2: "mid\n18k-42k", 3: "large\n42k-152k"}
    order = [1, 2, 3]; x = range(len(order)); w = 0.34
    fig, ax = styled_ax(
        "Small loans are the riskiest band (5.2% vs 1.7%) — not large loans",
        "30+ DPD at MOB3 by amount tercile and origination era (age-controlled)")
    for i, era in enumerate(["pre_drift", "post_drift"]):
        sub = df[df.era == era].set_index("amount_band").reindex(order)
        ax.bar([xi + (i - 0.5) * w for xi in x], sub["mob3_delinq_30plus"], w,
               label=era.replace("_", " "), color=(MUTE if era == "pre_drift" else ACCENT))
    ax.set_xticks(list(x)); ax.set_xticklabels([bands[b] for b in order])
    ax.set_ylabel("30+ DPD at MOB3"); ax.legend(frameon=False, fontsize=8)
    save(fig, "chart-q4-amount-band")
    alt.append(("chart-q4-amount-band",
                "Grouped bars of MOB3 30+ DPD by amount tercile and era; small loans ~5%, "
                "large loans ~2%, with large loans rising modestly post-drift."))


def chart_q5():
    df = read("q5_score_dist")
    bins = sorted(df["score_bin"].unique())
    x = range(len(bins)); w = 0.4
    base = df[df.period == "base"].set_index("score_bin").reindex(bins)
    rec = df[df.period == "recent"].set_index("score_bin").reindex(bins)
    fig, ax = styled_ax(
        "App-score has drifted down (PSI 0.45 -> retrain)",
        "Application-score distribution: pre vs post 2024-07-01")
    ax.bar([xi - w / 2 for xi in x], base["pct"], w, label="base (pre-drift)", color=MUTE)
    ax.bar([xi + w / 2 for xi in x], rec["pct"], w, label="recent (post-drift)", color=ACCENT)
    ax.set_xticks(list(x)); ax.set_xticklabels([b.split(" ", 1)[1] for b in bins], fontsize=8)
    ax.set_ylabel("share of loans"); ax.legend(frameon=False, fontsize=8)
    ax.text(0.98, 0.92, "PSI = 0.45  (>0.25 = retrain)", transform=ax.transAxes,
            ha="right", fontsize=9.5, fontweight="bold", color=ACCENT)
    save(fig, "chart-q5-score-psi")
    alt.append(("chart-q5-score-psi",
                "Side-by-side score distribution for pre- and post-drift loans; the recent "
                "distribution shifts toward lower scores, PSI 0.45."))


def chart_q6():
    df = read("q6_revenue_risk").set_index("segment").reindex(SEG_ORDER)
    fig, ax = styled_ax(
        "Subprime has the worst loss-to-revenue (0.21) — most revenue-efficient to throttle",
        "Expected loss as a share of expected revenue, by segment")
    colors = [SEGMENT_COLORS[s] for s in df.index]
    bars = ax.bar(df.index, df["loss_to_rev"], color=colors, width=0.55)
    for b, v in zip(bars, df["loss_to_rev"]):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.004, f"{v:.2f}", ha="center", fontsize=9)
    ax.set_ylabel("loss-to-revenue ratio"); ax.set_ylim(0, max(df["loss_to_rev"]) * 1.25)
    save(fig, "chart-q6-revenue-risk")
    alt.append(("chart-q6-revenue-risk",
                "Bar chart of loss-to-revenue ratio by segment; subprime 0.21, near_prime 0.19, "
                "prime 0.11."))


def write_alt_text():
    lines = ["# Chart alt text\n"]
    for name, text in alt:
        lines.append(f"- **{name}.png** — {text}\n")
    path = os.path.join(os.path.dirname(__file__), "..", "docs", "charts", "alt-text.md")
    with open(path, "w") as f:
        f.write("\n".join(lines))
    print("  wrote docs/charts/alt-text.md")


if __name__ == "__main__":
    chart_q1(); chart_q3(); chart_q4(); chart_q5(); chart_q6()
    write_alt_text()
    print("Done.")
