"""Open DuckDB, clean the data, and run the numbered queries in sql/."""
import pathlib
import duckdb

ROOT = pathlib.Path(__file__).parent


def connect(retail=None, ab=None):
    retail = retail or ROOT / "data" / "online_retail.csv"
    ab = ab or ROOT / "data" / "cookie_cats.csv"
    con = duckdb.connect()
    sql = (ROOT / "sql" / "00_clean.sql").read_text()
    con.execute(sql.replace("{retail}", str(retail)).replace("{ab}", str(ab)))
    return con


def query(con, name):
    """Run sql/<name>.sql and return a DataFrame."""
    return con.execute((ROOT / "sql" / f"{name}.sql").read_text()).df()


if __name__ == "__main__":
    con = connect()
    for path in sorted((ROOT / "sql").glob("*.sql")):
        if not path.stem.startswith("00"):
            print(f"\n== {path.stem}")
            print(query(con, path.stem).to_string(index=False))
