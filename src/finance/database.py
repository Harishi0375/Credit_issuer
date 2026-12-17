"""Market database (SQLite): build it from bonds.csv plus demo history, and read it
with fixed, read-only queries. Agents never write SQL themselves."""
import csv
import sqlite3

from src import config

# Demo weekly prices (oldest first), ending at the price in bonds.csv.
# BAS-2032 falls in the last week, so its spread widens: a test case for "why did it move?"
DEMO_DATES = ["2026-10-12", "2026-10-19", "2026-10-26", "2026-11-02", "2026-11-09",
              "2026-11-16", "2026-11-23", "2026-11-30", config.AS_OF_DATE]
DEMO_HISTORY = {
    "SIE-2029-DEMO": [99.05, 99.10, 99.00, 99.15, 99.20, 99.10, 99.25, 99.15, 99.20],
    "SIE-2033-DEMO": [98.00, 98.05, 97.95, 98.10, 98.15, 98.05, 98.20, 98.05, 98.10],
    "BAS-2028-DEMO": [99.50, 99.55, 99.45, 99.60, 99.65, 99.55, 99.60, 99.55, 99.60],
    "BAS-2032-DEMO": [99.40, 99.45, 99.35, 99.50, 99.55, 99.45, 99.50, 99.60, 98.40],
}

SCHEMA = """
CREATE TABLE bonds (
    bond_id TEXT PRIMARY KEY, issuer TEXT NOT NULL, coupon REAL NOT NULL,
    maturity TEXT NOT NULL, rating TEXT, seniority TEXT);
CREATE TABLE prices (
    bond_id TEXT NOT NULL REFERENCES bonds(bond_id), date TEXT NOT NULL, price REAL NOT NULL,
    PRIMARY KEY (bond_id, date));
CREATE TABLE benchmark_yields (
    tenor_years INTEGER PRIMARY KEY, yield_pct REAL NOT NULL);
"""


def build() -> None:
    """Create market.db from scratch: bond terms, demo price history, benchmark curve."""
    config.MARKET_DB.unlink(missing_ok=True)
    with sqlite3.connect(config.MARKET_DB) as db:
        db.executescript(SCHEMA)
        with open(config.BONDS_CSV) as f:
            for row in csv.DictReader(f):
                db.execute("INSERT INTO bonds VALUES (?, ?, ?, ?, ?, ?)",
                           (row["bond_id"], row["issuer"], float(row["coupon"]),
                            row["maturity"], row["rating"], row["seniority"]))
                history = DEMO_HISTORY.get(row["bond_id"], [float(row["price"])])
                for date, price in zip(DEMO_DATES[-len(history):], history):
                    db.execute("INSERT INTO prices VALUES (?, ?, ?)", (row["bond_id"], date, price))
        db.executemany("INSERT INTO benchmark_yields VALUES (?, ?)",
                       config.BENCHMARK_YIELDS.items())
    print(f"built {config.MARKET_DB}")


def _read_only():
    """Read-only connection: these functions can never change the data."""
    db = sqlite3.connect(f"file:{config.MARKET_DB}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def get_bonds(issuer: str) -> list[dict]:
    """All bonds of one issuer, with the latest price."""
    sql = """SELECT b.*, p.price, p.date AS price_date
             FROM bonds b JOIN prices p ON p.bond_id = b.bond_id
             WHERE b.issuer = ? AND p.date = (SELECT MAX(date) FROM prices WHERE bond_id = b.bond_id)"""
    with _read_only() as db:
        return [dict(r) for r in db.execute(sql, (issuer,))]


def get_price_history(bond_id: str) -> list[dict]:
    """All stored prices of one bond, oldest first."""
    with _read_only() as db:
        return [dict(r) for r in db.execute(
            "SELECT date, price FROM prices WHERE bond_id = ? ORDER BY date", (bond_id,))]


def get_benchmark_curve() -> dict[int, float]:
    """Government benchmark yield (%) per maturity in years."""
    with _read_only() as db:
        return {r["tenor_years"]: r["yield_pct"]
                for r in db.execute("SELECT * FROM benchmark_yields ORDER BY tenor_years")}


def get_bond(bond_id: str) -> dict | None:
    """One bond's terms with its latest price, or None if it doesn't exist."""
    sql = """SELECT b.*, p.price, p.date AS price_date
             FROM bonds b JOIN prices p ON p.bond_id = b.bond_id
             WHERE b.bond_id = ?
             ORDER BY p.date DESC LIMIT 1"""
    with _read_only() as db:
        row = db.execute(sql, (bond_id,)).fetchone()
        return dict(row) if row else None


if __name__ == "__main__":
    build()
    for bond in get_bonds("BASF"):
        print(bond)
    print(get_price_history("BAS-2032-DEMO")[-2:])
    print(get_benchmark_curve())