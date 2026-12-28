"""Build results/retention_workbook.xlsx: customer rows plus live Excel formulas."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from db import ROOT, connect, query

HEAD, NOTE = PatternFill("solid", fgColor="E8EEF7"), Font(name="Arial", size=9, italic=True, color="595959")
BOLD, BASE, INPUT = Font(name="Arial", bold=True), Font(name="Arial"), Font(name="Arial", color="0000FF")
YELLOW = PatternFill("solid", fgColor="FFFF00")


def table(ws, row, rows, formats=()):
    """Write rows from column A; the first one is the header."""
    for i, values in enumerate(rows):
        for j, value in enumerate(values, 1):
            cell = ws.cell(row + i, j, value)
            cell.font = BOLD if i == 0 else BASE
            if i == 0:
                cell.fill, cell.alignment = HEAD, Alignment(wrap_text=True, vertical="top")
            elif j <= len(formats) and formats[j - 1]:
                cell.number_format = formats[j - 1]


def title(ws, text, note, widths):
    ws["A1"], ws["A2"] = text, note
    ws["A1"].font, ws["A2"].font = Font(name="Arial", bold=True, size=14), NOTE
    ws.sheet_view.showGridLines = False
    for col, width in zip("ABCDEFG", widths):
        ws.column_dimensions[col].width = width


def build(con, path):
    wb = Workbook()
    su, seg, tim, plan, ab, cu = (wb.active, *(wb.create_sheet(n) for n in
                                  ("Segments", "Timing", "Test planner", "AB test", "Customers")))
    su.title = "Summary"
    df = con.execute("""SELECT customer, first_date, ROUND(first_value, 2) AS first_value, first_products,
                        days_to_second FROM new_customers ORDER BY first_date, customer""").df()
    last = len(df) + 1
    rng = lambda c: f"Customers!${c}$2:${c}${last}"

    table(cu, 1, [["Customer", "First order date", "First order value (GBP)", "Products in first order",
                   "Days to second order", "Repeat in 90 days"]])
    for i, r in enumerate(df.itertuples(), 2):
        gap = None if pd.isna(r.days_to_second) else int(r.days_to_second)
        row = [r.customer, r.first_date.to_pydatetime(), r.first_value, r.first_products, gap,
               f'=IF(E{i}="",0,IF(E{i}<=90,1,0))']
        for j, (value, fmt) in enumerate(zip(row, ["@", "dd mmm yyyy", "#,##0.00", "0", "0", "0"]), 1):
            cell = cu.cell(i, j, value)
            cell.font, cell.number_format = BASE, fmt
    for col, width in zip("ABCDEF", (12, 16, 16, 16, 16, 14)):
        cu.column_dimensions[col].width = width
    cu.freeze_panes, cu.auto_filter.ref = "A2", f"A1:F{last}"

    title(seg, "Does a bigger first order mean more repeats?",
          "Groups are quartiles of first order value. Shows a link, not proof of cause.", (22, 14, 14, 13, 13, 14))
    edge = lambda q: 0 if q == 0 else f"=QUARTILE({rng('C')},{q})"
    rows = [["Group", "From (GBP)", "Up to (GBP)", "Customers", "Repeated", "Repeat rate"]]
    for q in range(4):
        r = 5 + q
        cond = f'{rng("C")},">"&B{r},{rng("C")},"<="&C{r}'
        rows.append([("Smallest quarter", "Second quarter", "Third quarter", "Largest quarter")[q],
                     edge(q), edge(q + 1), f"=COUNTIFS({cond})", f'=COUNTIFS({cond},{rng("F")},1)', f"=E{r}/D{r}"])
    rows.append(["All", None, None, "=SUM(D5:D8)", "=SUM(E5:E8)", "=E9/D9"])
    table(seg, 4, rows, (None, "#,##0.00", "#,##0.00", "#,##0", "#,##0", "0.0%"))

    title(tim, "When does the second order arrive?",
          "Share is of all new customers, including those who never came back.", (18, 14, 18))
    rows = [["By day", "Customers", "Share of new customers"]]
    for i, day in enumerate(range(10, 91, 10)):
        r = 5 + i
        rows.append([day, f'=COUNTIFS({rng("E")},"<="&A{r},{rng("E")},">0")', f"=B{r}/COUNTA({rng('A')})"])
    table(tim, 4, rows, ("0", "#,##0", "0.0%"))

    title(plan, "How long would an A/B test take?",
          "Change the yellow cells. Two-sided test of two proportions, equal groups.", (44, 16))
    monthly = con.execute(
        "SELECT ROUND(COUNT(*) / 8.0) FROM new_customers WHERE first_date < DATE '2011-09-01'").fetchone()[0]
    table(plan, 4, [["Input", "Value"], ["Repeat rate today", "=Segments!F9"], ["Lift to detect (points)", 0.05],
                    ["Significance level", 0.05], ["Power", 0.8], ["New customers per month (Jan-Aug 2011 average)", monthly],
                    ["Users needed per group",
                     "=ROUNDUP(((NORMSINV(1-B7/2)*SQRT(2*(B5+B6/2)*(1-B5-B6/2))+NORMSINV(B8)*SQRT(B5*(1-B5)"
                     "+(B5+B6)*(1-B5-B6)))/B6)^2,0)"],
                    ["Months to fill both groups", "=2*B10/B9"]])
    for r, fmt in zip(range(5, 12), ("0.0%", "0.0%", "0%", "0%", "#,##0", "#,##0", "0.0")):
        plan.cell(r, 2).number_format = fmt
    for r in range(6, 10):
        plan.cell(r, 2).font, plan.cell(r, 2).fill = INPUT, YELLOW

    title(ab, "Cookie Cats A/B test: first gate at level 30 or 40",
          "90,189 players. Raw counts from sql/07_ab_retention.sql; everything else is a formula.", (30, 16, 16, 16))
    d = query(con, "07_ab_retention").set_index("version")
    a, b = d.loc["gate_30"], d.loc["gate_40"]
    test = lambda n: [f"=C{n}/C5-B{n}/B5",
                      f"=2*(1-NORMSDIST(ABS((C{n}/C5-B{n}/B5)/SQRT((B{n}+C{n})/(B5+C5)*(1-(B{n}+C{n})/(B5+C5))*(1/B5+1/C5)))))"]
    d1, d7 = test(6), test(7)
    table(ab, 4, [["", "Gate 30 (control)", "Gate 40 (variant)"], ["Players", int(a.players), int(b.players)],
                  ["Back on day 1", int(a.back_day1), int(b.back_day1)], ["Back on day 7", int(a.back_day7), int(b.back_day7)],
                  ["Day-1 retention", "=B6/B5", "=C6/C5"], ["Day-7 retention", "=B7/B5", "=C7/C5"]],
          (None, "#,##0", "#,##0"))
    for r in (8, 9):
        for c in (2, 3):
            ab.cell(r, c).number_format = "0.00%"
    table(ab, 12, [["Variant minus control", "Difference", "p-value"], ["Day 1", *d1], ["Day 7", *d7]],
          (None, "+0.00%;-0.00%", "0.0000"))
    ab["A16"], ab["B16"] = "Split check p-value (50/50)", "=CHIDIST(((B5-(B5+C5)/2)^2+(C5-(B5+C5)/2)^2)/((B5+C5)/2),1)"
    ab["A16"].font, ab["B16"].font, ab["B16"].number_format = BASE, BASE, "0.0000"
    ab["A17"] = "Below 0.01 means the split itself looks uneven: check the assignment before trusting the result."
    ab["A17"].font = NOTE

    title(su, "Repeat purchase: summary", "Every number links to another sheet. Data: UCI Online Retail, 2010-2011.", (46, 16))
    table(su, 4, [["Metric", "Value"], ["New customers studied", "=Segments!D9"], ["Repeat within 90 days", "=Segments!F9"],
                  ["Repeat by day 30", "=Timing!C7"], ["Repeat by day 60", "=Timing!C10"],
                  ["Repeat rate, smallest first orders", "=Segments!F5"], ["Repeat rate, largest first orders", "=Segments!F8"],
                  ["Users per group to detect the planned lift", "='Test planner'!B10"],
                  ["Months that test would take", "='Test planner'!B11"]])
    for r, fmt in zip(range(5, 13), ("#,##0", "0.0%", "0.0%", "0.0%", "0.0%", "0.0%", "#,##0", "0.0")):
        su.cell(r, 2).number_format = fmt
    wb.save(path)


if __name__ == "__main__":
    (ROOT / "results").mkdir(exist_ok=True)
    build(connect(), ROOT / "results" / "retention_workbook.xlsx")
    print("results/retention_workbook.xlsx")
