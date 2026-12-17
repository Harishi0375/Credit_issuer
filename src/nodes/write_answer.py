"""Node: write the final answer to an open question from the gathered evidence only,
then check with code that every number in the answer appears in that evidence."""
from src.graphs.state import QuestionState
from src.llm import get_reliable_chat_model
from src.nodes.check import NUMBER, normalise

RULES = """Answer the credit analyst's question using ONLY the findings below.
- Keep every figure exactly as given, with its page or as-of date.
- Say clearly what could not be found.
- Do not calculate or add numbers that aren't in the findings.
- Be brief: a few sentences or a short list."""


def unsupported_numbers(answer: str, findings: str) -> list[str]:
    """Numbers in the answer that appear nowhere in the findings (a simple hallucination check)."""
    known = {normalise(n) for n in NUMBER.findall(findings)}
    return sorted({n for n in NUMBER.findall(answer) if normalise(n) and normalise(n) not in known})


def collect_findings(state: QuestionState) -> str:
    """Everything the writer may use: report passages, market-data results, and what is missing."""
    parts = [f"REPORT EVIDENCE:\n{state['evidence'] or 'none found'}",
             f"MARKET DATA:\n{state['market_findings'] or 'none'}"]
    if state["missing"]:
        parts.append(f"NOT FOUND IN THE REPORTS: {state['missing']}")
    return "\n\n".join(parts)


async def write_answer(state: QuestionState) -> dict:
    findings = collect_findings(state)
    reply = await get_reliable_chat_model().ainvoke(
        [("system", RULES), ("user", f"QUESTION: {state['question']}\n\nFINDINGS:\n{findings}")])
    warnings = [f"Number not found in the findings: {n}"
                for n in unsupported_numbers(reply.text, findings)]
    return {"answer": reply.text, "warnings": warnings}
