# Repeat Purchase and Retention Analytics

Why do so many new customers of an online store order once and never return, and what should the product team try first? This project answers that with SQL on real order data, an Excel workbook for the business view, and an A/B test read-out.

![tests](https://github.com/Vaishu2524/repeat-purchase-analytics/actions/workflows/ci.yml/badge.svg)

## What I found

1. **The first repeat is the hardest step.** Of 2,484 new customers, **40.7%** order again within 90 days. After the second order the rate is **59.2%**, and after the third **69.7%**.
2. **Second orders arrive steadily.** Half of the customers who repeat within 90 days do so by day 41, and the middle half between day 22 and day 63. There is no sharp peak, so one reminder on one day would miss many people.
3. **Bigger first orders go with more repeats.** The largest quarter of first orders repeats at **48.3%**, against **33.2%** for the smallest (p < 0.001). This is a link, not proof of cause.
4. **A/B test read-out:** in a separate test with 90,189 mobile game players, moving a gate from level 30 to level 40 lowered day-7 retention by **0.82 points** (95% CI 0.31 to 1.33, p = 0.002). My advice is not to launch it. The two groups are also less equal in size than a 50/50 split should give (p = 0.009), so the assignment needs a check.

![Repeat rate by order](results/repeat_by_order.png)
![Time to second order](results/time_to_second_order.png)

The proposed product change and its test plan are in [PRODUCT_BRIEF.md](PRODUCT_BRIEF.md). All numbers are in [results/results.md](results/results.md).

## Run it

```bash
pip install -r requirements.txt
python download_data.py      # two public files, about 48 MB
python db.py                 # prints the 7 SQL analyses
python analysis.py           # statistics, charts, results/results.md
python build_workbook.py     # results/retention_workbook.xlsx
python -m pytest -q          # 10 tests, no download needed
```

## Files

| Path | What it does |
| --- | --- |
| `sql/00_clean.sql` | Cleans raw invoice lines and builds the orders and new-customer tables |
| `sql/01` to `sql/07` | Data quality, order funnel, cohort retention, timing, first order value, one-time vs repeat revenue, A/B test |
| `analysis.py` | Two-proportion z-test, confidence intervals, sample size, charts |
| `build_workbook.py` | Excel workbook: 2,484 customer rows, `COUNTIFS` and `QUARTILE` summaries, a test planner with editable inputs |

## Decisions that change the numbers

- **Washout month.** The file starts on 1 December 2010, so a customer first seen that month may be an old one. Only customers first seen from January 2011 count as new. Without this rule the 90-day repeat rate would look like 45% instead of 41%.
- **Full follow-up.** A customer counts only if 90 days of data exist after the first order. Otherwise recent customers would look lost when they simply have not had time to return.
- **Same-day invoices are one order**, so a split basket is not counted as a repeat.

## Limits

- Many customers of this store are wholesalers, so the rates will not carry over to a consumer brand. The method does.
- Customers who reach a third or fourth order were keener from the start. Pushing someone to a second order will not automatically give them the 59% rate. Only a test can show the effect.
- The data covers one year, with no app or website events, so I can see orders but not why people left.

## Data

- [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail): 541,909 rows, December 2010 to December 2011.
- Cookie Cats A/B test: 90,189 players, a public teaching dataset.
