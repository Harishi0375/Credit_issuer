from typing import TypedDict


class BriefState(TypedDict):
    issuer: str
    evidence: str
    bonds: list[dict]
    brief: dict | None
    problems: list[str]
    feedback: str
    revisions: int
    approved: bool


# ---------- Open questions (fixed pipeline: retrieval agent -> calculation agent -> writer) ----------
class QuestionState(TypedDict):
    question: str
    issuers: list[str]          # known issuers named in the question (found by code, not a model)
    query: str                  # the search query for the next retrieval attempt
    queries_tried: list[str]
    attempts: int               # retrieval attempts so far (capped by MAX_RETRIEVAL_ATTEMPTS)
    seen_ids: list[str]         # chunk ids already in the evidence, so repeats aren't added twice
    evidence: str               # every report passage found so far, labelled with issuer and page
    evidence_ok: bool           # the retrieval agent's judgement: is the evidence enough?
    missing: str                # what it still couldn't find
    market_findings: str        # the calculation agent's report from the market-data tools
    answer: str
    warnings: list[str]
