"""Bond calculations in plain Python. No AI here."""
import math
from datetime import date


def bond_price(coupon_rate: float, years: int, yield_pct: float, face: float = 100.0) -> float:
    """Price of a bond with annual coupons, given its yield in percent."""
    coupon = face * coupon_rate / 100
    y = yield_pct / 100
    price = 0.0
    for t in range(1, years + 1):
        price += coupon / (1 + y) ** t      # today's value of each coupon
    price += face / (1 + y) ** years        # today's value of the repayment
    return price


def bond_yield(price: float, coupon_rate: float, years: int, face: float = 100.0) -> float:
    """Yield to maturity in percent, found by bisection."""
    low, high = -0.99, 100.0
    for _ in range(200):
        mid = (low + high) / 2
        if bond_price(coupon_rate, years, mid, face) > price:
            low = mid       # price too high, so the yield must be higher
        else:
            high = mid      # price too low, so the yield must be lower
    return round(mid, 4)


def spread_bp(bond_yield_pct: float, benchmark_yield_pct: float) -> float:
    """Credit spread in basis points."""
    return round((bond_yield_pct - benchmark_yield_pct) * 100, 1)


def years_to_maturity(maturity: str, today: date | None = None) -> int:
    """Whole years from today to a maturity date like '2032-11-10' (at least 1)."""
    today = today or date.today()
    days = (date.fromisoformat(maturity) - today).days
    return max(1, round(days / 365.25))

def interpolate_yield(curve: dict[int, float], years: float) -> float:
    """Benchmark yield (%) for any maturity, by straight-line interpolation on the curve.
    Outside the curve's range, the nearest end is used."""
    shortest, longest = min(curve), max(curve)
    if years <= shortest:
        return curve[shortest]
    if years >= longest:
        return curve[longest]
    low = max(t for t in curve if t <= years)
    high = min(t for t in curve if t >= years)
    if low == high:
        return curve[low]
    weight = (years - low) / (high - low)
    return curve[low] + weight * (curve[high] - curve[low])


if __name__ == "__main__":
    assert math.isclose(bond_price(4, 5, 4.0), 100.0, abs_tol=1e-9)        # yield = coupon gives par
    assert math.isclose(bond_yield(97, 4, 5), 4.6869, abs_tol=1e-4)        # worked example
    assert bond_price(4, 5, 5.0) < bond_price(4, 5, 4.0)                   # price down, yield up
    assert math.isclose(spread_bp(4.6869, 2.3), 238.7, abs_tol=0.1)        # spread
    assert years_to_maturity("2031-11-21", today=date(2026, 11, 21)) == 5  # fixed date for a stable test
    print("All bond_math tests passed")