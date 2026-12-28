"""Statistics, charts and results/results.md. Run after download_data.py."""
import json
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

from db import ROOT, connect, query

OUT = ROOT / "results"
BLUE, INK, MUTED, GRID = "#2a78d6", "#0b0b0b", "#52514e", "#e1e0d9"


def two_proportion_test(x1, n1, x2, n2):
    """Difference p2 - p1 with a 95% confidence interval and a two-sided z-test p-value."""
    p1, p2 = x1 / n1, x2 / n2
    pooled = (x1 + x2) / (n1 + n2)
    z = (p2 - p1) / math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    diff = p2 - p1
    return {"diff": diff, "low": diff - 1.96 * se, "high": diff + 1.96 * se,
            "p_value": 2 * stats.norm.sf(abs(z))}


def sample_size(p1, lift, alpha=0.05, power=0.8):
    """Users needed in EACH group to detect p1 -> p1 + lift."""
    p2 = p1 + lift
    mean = (p1 + p2) / 2
    za, zb = stats.norm.ppf(1 - alpha / 2), stats.norm.ppf(power)
    top = za * math.sqrt(2 * mean * (1 - mean)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))
    return math.ceil((top / lift) ** 2)


def compute(con):
    funnel = query(con, "02_order_funnel")
    timing = con.execute(
        "SELECT days_to_second FROM new_customers WHERE repeat_90d").df()["days_to_second"]
    value = query(con, "05_first_order_value")
    ab = query(con, "07_ab_retention").set_index("version")
    low, high = value.iloc[0], value.iloc[-1]
    a, b = ab.loc["gate_30"], ab.loc["gate_40"]
    monthly_new = con.execute(
        "SELECT COUNT(*) / 8.0 FROM new_customers WHERE first_date < DATE '2011-09-01'").fetchone()[0]
    base = float(funnel.repeat_rate_90d[0])
    need = {str(l): sample_size(base, l) for l in (0.05, 0.10)}
    return {
        "quality": query(con, "01_data_quality").iloc[0].astype(int).to_dict(),
        "repeat_after_order": {int(r.order_no): round(float(r.repeat_rate_90d), 4)
                               for r in funnel.itertuples()},
        "median_days_to_second": float(timing.median()),
        "middle_half_days": [float(timing.quantile(q)) for q in (0.25, 0.75)],
        "first_order_value": {
            "lowest_quarter": float(low.repeat_rate_90d), "highest_quarter": float(high.repeat_rate_90d),
            **two_proportion_test(low.repeated, low.customers, high.repeated, high.customers)},
        "ab_day1": two_proportion_test(a.back_day1, a.players, b.back_day1, b.players),
        "ab_day7": two_proportion_test(a.back_day7, a.players, b.back_day7, b.players),
        # Was the 50/50 split really 50/50? A small p-value is a warning sign.
        "ab_split_check_p": float(stats.chisquare([a.players, b.players]).pvalue),
        "new_customers_per_month": round(monthly_new),
        "experiment_users_per_group": need,
        "experiment_months": {k: round(2 * n / monthly_new, 1) for k, n in need.items()},
    }


def style(ax, title):
    ax.set_title(title, loc="left", fontsize=12, color=INK, pad=14, fontweight="bold")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#c3c2b7")
    ax.tick_params(length=0, colors=MUTED)
    ax.set_axisbelow(True)


def charts(con):
    f = query(con, "02_order_funnel")
    fig, ax = plt.subplots(figsize=(7, 3.8), dpi=150)
    bars = ax.bar([f"After order {n}" for n in f.order_no], f.repeat_rate_90d * 100, width=0.5, color=BLUE)
    for bar, n in zip(bars, f.customers):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.5,
                f"{bar.get_height():.0f}%", ha="center", color=INK, fontweight="bold")
        ax.text(bar.get_x() + bar.get_width() / 2, 3, f"n={n:,}", ha="center", color="white", fontsize=8)
    ax.set_yticks([])
    style(ax, "The first repeat is the hardest: share ordering again within 90 days")
    fig.tight_layout(); fig.savefig(OUT / "repeat_by_order.png"); plt.close(fig)

    t = query(con, "04_time_to_second_order")
    days, share = [0] + [10 * (i + 1) for i in range(len(t))], [0] + list(t.cumulative_share_of_new * 100)
    fig, ax = plt.subplots(figsize=(7, 3.8), dpi=150)
    ax.plot(days, share, color=BLUE, linewidth=2)
    for d in (30, 60, 90):
        y = share[d // 10]
        ax.plot(d, y, "o", color=BLUE, markersize=8, markeredgecolor="white", markeredgewidth=2)
        ax.annotate(f"{y:.0f}% by day {d}", (d, y), xytext=(-8, 8), textcoords="offset points",
                    ha="right", color=INK)
    ax.set_ylim(0, 48); ax.set_xlim(0, 93); ax.set_xticks(range(0, 91, 10))
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_xlabel("Days after first order", color=MUTED)
    style(ax, "Second orders arrive steadily, with no sharp peak")
    fig.tight_layout(); fig.savefig(OUT / "time_to_second_order.png"); plt.close(fig)


def write_markdown(m):
    r, v, d1, d7 = m["repeat_after_order"], m["first_order_value"], m["ab_day1"], m["ab_day7"]
    pct = lambda x: f"{100 * x:.1f}%"
    ci = lambda t: f"{100 * t['low']:+.2f} to {100 * t['high']:+.2f} points"
    p = lambda t: "< 0.001" if t["p_value"] < 0.001 else f"{t['p_value']:.3f}"
    lines = [
        "# Results", "", "Written by `python analysis.py`. Do not edit by hand.", "",
        "| Metric | Value |", "| --- | --- |",
        f"| Raw rows, clean rows | {m['quality']['raw_rows']:,}, {m['quality']['clean_rows']:,} |",
        f"| New customers with 90 days of follow-up | {m['quality']['new_customers_with_90d_followup']:,} |",
        *[f"| Order again within 90 days, after order {k} | {pct(x)} |" for k, x in r.items()],
        f"| Median days to second order (90-day repeaters) | {m['median_days_to_second']:.0f} |",
        f"| Middle half of second orders | day {m['middle_half_days'][0]:.0f} to {m['middle_half_days'][1]:.0f} |",
        f"| Repeat rate, smallest quarter of first orders | {pct(v['lowest_quarter'])} |",
        f"| Repeat rate, largest quarter of first orders | {pct(v['highest_quarter'])} (p {p(v)}) |",
        f"| A/B day-1 retention, variant minus control | {100 * d1['diff']:+.2f} points (95% CI {ci(d1)}, p = {p(d1)}) |",
        f"| A/B day-7 retention, variant minus control | {100 * d7['diff']:+.2f} points (95% CI {ci(d7)}, p = {p(d7)}) |",
        f"| A/B split check (chi-square) | p = {m['ab_split_check_p']:.4f} |",
        *[f"| Test size to detect +{100 * float(k):.0f} points | {n:,} per group, about "
          f"{m['experiment_months'][k]} months of new customers |"
          for k, n in m["experiment_users_per_group"].items()],
    ]
    (OUT / "results.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    con = connect()
    metrics = compute(con)
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
    charts(con)
    write_markdown(metrics)
    print((OUT / "results.md").read_text())
