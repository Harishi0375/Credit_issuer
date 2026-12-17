"""MCP server exposing read-only market data and bond maths as tools.
Run by the client as a subprocess: python -m src.mcp_server.market_server"""
from datetime import date

from mcp.server.fastmcp import FastMCP


from src import config
from src.finance import bond_math, database

mcp = FastMCP("market-data")


@mcp.tool()
def list_bonds(issuer: str) -> list[dict]:
    """List all bonds of one issuer with their fixed terms and latest price.

    Use this to find which bonds an issuer has before analysing them.
    Returns bond_id, issuer, coupon (%), maturity (YYYY-MM-DD), rating, seniority,
    price (per 100 face value) and price_date for each bond.
    """
    bonds = database.get_bonds(issuer)
    if not bonds:
        raise ValueError(f"No bonds found for issuer '{issuer}'. Check the issuer name, e.g. 'BASF'.")
    return bonds


@mcp.tool()
def price_history(bond_id: str) -> list[dict]:
    """Get the stored price history of one bond, oldest first.

    Use this to see how a bond's price has moved over time, for example to check
    whether its price fell (and its spread widened) in the last week.
    Returns a list of {"date": "YYYY-MM-DD", "price": float}, with prices per 100 face value.
    Use list_bonds first if you don't know the bond_id (for example "BAS-2032-DEMO").
    """
    history = database.get_price_history(bond_id)
    if not history:
        raise ValueError(f"No price history found for '{bond_id}'. "
                         "Check the bond_id with list_bonds.")
    return history


#below two functions use bond_maths (and database)
@mcp.tool()
def benchmark_yield(years: float) -> float:
    """Get the government benchmark yield (in %) for a given maturity in years.

    Use this to compare a bond's yield with a risk-free rate of the same maturity;
    the difference is the bond's credit spread.
    Interpolates linearly between the stored maturities (1 to 10 years). Maturities
    below 1 year use the 1-year yield, and above 10 years use the 10-year yield.
    Example: years=3.5 returns the yield halfway between the 3- and 4-year points.
    """

    curve = database.get_benchmark_curve()
    if not curve:
        raise ValueError("No benchmark curve in the database. Rebuild it with src.finance.database.")
    return round(bond_math.interpolate_yield(curve, years), 4)

@mcp.tool()
def bond_analytics(bond_id: str) -> dict:
    """Calculate a bond's yield to maturity and credit spread from its latest price.

    Use this when you need a bond's yield or spread, for example for a credit brief or
    to judge whether a bond pays enough for its risk. All maths is done in code.
    Returns the bond's terms (issuer, coupon %, maturity, rating, seniority, price,
    price_date) plus: years_to_maturity, yield_pct (yield to maturity, %),
    benchmark_pct (government yield for the same maturity, %), spread_bp (basis points)
    and as_of (the date the calculation is based on).
    Use list_bonds first if you don't know the bond_id (for example "BAS-2032-DEMO").
    """
    # 1. Find the bond: its terms and latest price from the database
    bond = database.get_bond(bond_id)
    if bond is None:
        raise ValueError(f"Unknown bond_id '{bond_id}'. Check the bond_id with list_bonds.")

    # 2. Years to maturity, counted from the fixed as-of date (never today's date)
    as_of = date.fromisoformat(config.AS_OF_DATE)
    years = bond_math.years_to_maturity(bond["maturity"], today=as_of)

    # 3. Yield to maturity from the price, coupon and years
    yield_pct = bond_math.bond_yield(bond["price"], bond["coupon"], years)

    # 4. Government benchmark yield for the same maturity
    curve = database.get_benchmark_curve()
    benchmark_pct = round(bond_math.interpolate_yield(curve, years), 4)

    # 5. Credit spread: the extra yield over the benchmark, in basis points
    spread = bond_math.spread_bp(yield_pct, benchmark_pct)

    # 6. One result: the bond's terms plus the calculated numbers
    return {**bond,
            "years_to_maturity": years,
            "yield_pct": yield_pct,
            "benchmark_pct": benchmark_pct,
            "spread_bp": spread,
            "as_of": config.AS_OF_DATE}


    


if __name__ == "__main__":
    mcp.run()