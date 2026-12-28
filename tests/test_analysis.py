"""Small hand-made data, so every expected number can be checked by eye. No download needed."""
import pytest

from analysis import sample_size, two_proportion_test
from db import connect, query

HEADER = "InvoiceNo,StockCode,Description,Quantity,InvoiceDate,UnitPrice,CustomerID,Country\n"
ROWS = [
    "1,10001,OLD,1,12/5/2010 9:00,10,A,UK",      # A: first seen in the washout month
    "2,10001,OLD,1,2/1/2011 9:00,10,A,UK",
    "3,10001,MUG,2,1/10/2011 9:00,5,B,UK",       # B: repeats after exactly 90 days
    "4,10001,MUG,1,4/10/2011 9:00,5,B,UK",
    "5,10001,MUG,1,1/10/2011 9:00,5,C,UK",       # C: repeats after 91 days
    "6,10001,MUG,1,4/11/2011 9:00,5,C,UK",
    "7,10001,MUG,1,1/12/2011 9:00,5,D,UK",       # D: two invoices on one day = one order
    "8,10002,CUP,1,1/12/2011 15:00,5,D,UK",
    "C9,10001,MUG,-1,1/20/2011 9:00,5,D,UK",     # cancellation
    "10,POST,POSTAGE,1,1/21/2011 9:00,5,D,UK",   # not a product
    "11,10001,MUG,1,1/22/2011 9:00,5,,UK",       # no customer
    "12,10001,MUG,1,1/23/2011 9:00,0,D,UK",      # free item
    "3,10001,MUG,2,1/10/2011 9:00,5,B,UK",       # exact duplicate of invoice 3
    "13,10001,MUG,1,12/1/2011 9:00,5,E,UK",      # E: too new for 90 days of follow-up
]


@pytest.fixture()
def con(tmp_path):
    retail, ab = tmp_path / "retail.csv", tmp_path / "ab.csv"
    retail.write_text(HEADER + "\n".join(ROWS) + "\n")
    ab.write_text("userid,version,sum_gamerounds,retention_1,retention_7\n"
                  "1,gate_30,3,True,True\n2,gate_30,3,True,False\n3,gate_40,3,False,False\n")
    return connect(retail, ab)


def new_customer(con, name):
    return con.execute("SELECT days_to_second, repeat_90d FROM new_customers WHERE customer = ?", [name]).fetchone()


def test_washout_customer_is_not_new(con):
    assert new_customer(con, "A") is None


def test_day_90_counts_and_day_91_does_not(con):
    assert new_customer(con, "B") == (90, True)
    assert new_customer(con, "C") == (91, False)


def test_same_day_invoices_are_one_order_and_bad_rows_are_dropped(con):
    assert con.execute("SELECT COUNT(*), SUM(revenue) FROM orders WHERE customer = 'D'").fetchone() == (1, 10)


def test_duplicate_rows_are_counted_once(con):
    assert con.execute("SELECT revenue FROM orders WHERE customer = 'B' AND order_no = 1").fetchone()[0] == 10


def test_customer_without_full_follow_up_is_left_out(con):
    assert new_customer(con, "E") is None


def test_funnel_rate(con):
    first = query(con, "02_order_funnel").iloc[0]
    assert first.customers == 3 and first.ordered_again == 1


def test_ab_query(con):
    row = query(con, "07_ab_retention").set_index("version").loc["gate_30"]
    assert row.day1_retention == 1 and row.day7_retention == 0.5


def test_equal_groups_show_no_difference():
    r = two_proportion_test(50, 100, 50, 100)
    assert r["diff"] == 0 and r["p_value"] == pytest.approx(1)


def test_known_z_test():
    # 40/100 against 60/100 gives z = 2.828, p = 0.0047
    assert two_proportion_test(40, 100, 60, 100)["p_value"] == pytest.approx(0.0047, abs=1e-4)


def test_sample_size_matches_textbook_and_grows_for_smaller_lifts():
    assert sample_size(0.5, 0.1) == pytest.approx(388, abs=2)
    assert sample_size(0.4, 0.05) > 3 * sample_size(0.4, 0.10)
