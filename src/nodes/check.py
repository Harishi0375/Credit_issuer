"""Node: verify the draft with code, no model.
Every figure must appear on its cited page; every cited page must exist;
every bond number is recalculated independently from the database."""
import re
from datetime import date

from src import config
from src.finance import bond_math, database
from src.graphs.state import BriefState
from src.retrieval.search import get_index

NUMBER = re.compile(r"\(?-?\d[\d,]*(?:\.\d+)?\)?")


def normalise(number: str) -> str:
    """'(1,040)', '-1,040' and '1040' all become '1040', so formatting differences don't matter."""
    return re.sub(r"[^\d.]", "", number).rstrip(".")


def numbers_by_page(issuer: str) -> dict[int, set[str]]:
    """For every page of the issuer's reports, the set of numbers printed on it."""
    pages: dict[int, set[str]] = {}
    for chunk in get_index().chunks:
        if chunk["issuer"] == issuer:
            found = {normalise(n) for n in NUMBER.findall(chunk["text"])}
            pages.setdefault(chunk["page"], set()).update(found)
    return pages


def check_figures(brief: dict, pages: dict[int, set[str]]) -> list[str]:
    problems = []
    for fig in brief["key_figures"]:
        match = NUMBER.search(fig["value"])
        if not match:
            problems.append(f"'{fig['name']}' has no number in its value '{fig['value']}'.")
        elif fig["page"] not in pages:
            problems.append(f"'{fig['name']}' cites page {fig['page']}, which doesn't exist.")
        elif normalise(match.group()) not in pages[fig["page"]]:
            problems.append(f"'{fig['name']}' = {fig['value']} is not on page {fig['page']}.")
    for section in ("outlook", "risks"):
        for st in brief[section]:
            if st["page"] not in pages:
                problems.append(f"A {section} statement cites page {st['page']}, which doesn't exist.")
    return problems


def check_bonds(bonds: list[dict]) -> list[str]:
    """Recalculate every bond from the database and compare with what the MCP tool returned."""
    problems = []
    as_of = date.fromisoformat(config.AS_OF_DATE)
    curve = database.get_benchmark_curve()
    for b in bonds:
        ref = database.get_bond(b["bond_id"])
        if ref is None:
            problems.append(f"Bond {b['bond_id']} is not in the database.")
            continue
        years = bond_math.years_to_maturity(ref["maturity"], today=as_of)
        y = bond_math.bond_yield(ref["price"], ref["coupon"], years)
        spread = bond_math.spread_bp(y, round(bond_math.interpolate_yield(curve, years), 4))
        if abs(y - b["yield_pct"]) > 1e-3 or abs(spread - b["spread_bp"]) > 0.1:
            problems.append(f"Bond {b['bond_id']}: yield or spread doesn't match the recalculation.")
        if ref["rating"] != b["rating"]:
            problems.append(f"Bond {b['bond_id']}: rating {b['rating']} doesn't match the database.")
    return problems

def check_text_numbers(brief: dict, pages: dict[int, set[str]], evidence: str) -> list[str]:
    """Numbers in statements must be on their cited page; numbers in the summary must be in the evidence."""
    problems = []
    for section in ("outlook", "risks"):
        for st in brief[section]:
            for n in NUMBER.findall(st["text"]):
                if normalise(n) and normalise(n) not in pages.get(st["page"], set()):
                    problems.append(f"{section}: the number {n} is not on page {st['page']}.")
    known = {normalise(n) for n in NUMBER.findall(evidence)}
    for n in NUMBER.findall(brief["summary"]):
        if normalise(n) and normalise(n) not in known:
            problems.append(f"summary: the number {n} is not in the evidence.")
    return problems

def check(state: BriefState) -> dict:
    pages = numbers_by_page(state["issuer"])
    problems = (check_figures(state["brief"], pages)
                + check_text_numbers(state["brief"], pages, state["evidence"])
                + check_bonds(state["bonds"]))
    print(f"[check] {len(problems)} problem(s)")
    return {"problems": problems}