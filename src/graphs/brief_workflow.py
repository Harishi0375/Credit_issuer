"""The standard brief as a LangGraph workflow. Wiring only: which node runs after which.
Run: python -m src.graphs.brief_workflow BASF      (add --diagram to print the graph)"""
import asyncio
import json
import sys

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from src import config
from src.graphs.state import BriefState
from src.nodes.check import check
from src.nodes.gather_documents import gather_documents
from src.nodes.gather_market import gather_market
from src.nodes.review import human_review
from src.nodes.save import save
from src.nodes.write_brief import write_brief
from src.retrieval.search import check_issuer


def after_check(state: BriefState) -> str:
    """Failed checks go back to the writer (up to the limit); otherwise a person reviews."""
    if state["problems"] and state["revisions"] < config.MAX_REVISIONS:
        return "write_brief"
    return "human_review"


def after_review(state: BriefState) -> str:
    """Approved: save. Rejected: rewrite with the feedback, unless the limit is reached."""
    if state["approved"]:
        return "save"
    if state["revisions"] >= config.MAX_REVISIONS:
        return END
    return "write_brief"


def build_workflow():
    g = StateGraph(BriefState)
    g.add_node("gather_documents", gather_documents)
    g.add_node("gather_market", gather_market)
    g.add_node("write_brief", write_brief)
    g.add_node("check", check)
    g.add_node("human_review", human_review)
    g.add_node("save", save)

    g.add_edge(START, "gather_documents")                         # these two run in parallel
    g.add_edge(START, "gather_market")
    g.add_edge(["gather_documents", "gather_market"], "write_brief")   # waits for both
    g.add_edge("write_brief", "check")
    g.add_conditional_edges("check", after_check, ["write_brief", "human_review"])
    g.add_conditional_edges("human_review", after_review, ["save", "write_brief", END])
    g.add_edge("save", END)
    return g.compile(checkpointer=InMemorySaver())


def initial_state(issuer: str) -> BriefState:
    return {"issuer": issuer, "evidence": "", "bonds": [], "brief": None, "problems": [],
            "feedback": "", "revisions": 0, "approved": False}


def show_draft(payload: dict) -> None:
    print("\n===== DRAFT BRIEF =====")
    print(json.dumps(payload["brief"], indent=2, ensure_ascii=False))
    print("\n===== BONDS (from market data, as of {}) =====".format(config.AS_OF_DATE))
    for b in payload["bonds"]:
        print(f"{b['bond_id']}: price {b['price']}, yield {b['yield_pct']}%, "
              f"spread {b['spread_bp']} bp, rating {b['rating']}")
    print("\n===== CHECK PROBLEMS =====")
    for p in payload["problems"] or ["none"]:
        print("-", p)


async def run_brief(issuer: str) -> dict:
    issuer = check_issuer(issuer)
    app = build_workflow()
    run_config = {"configurable": {"thread_id": f"brief-{issuer}"}, "recursion_limit": 50}

    result = await app.ainvoke(initial_state(issuer), run_config)
    while "__interrupt__" in result:                  # the graph paused for human review
        show_draft(result["__interrupt__"][0].value)
        if input("\nApprove? (y/n): ").strip().lower() == "y":
            decision = {"approved": True}
        else:
            decision = {"approved": False, "feedback": input("Feedback for the next draft: ")}
        result = await app.ainvoke(Command(resume=decision), run_config)

    if not result.get("approved"):
        print("Stopped without saving: revision limit reached.")
    return result


if __name__ == "__main__":
    if "--diagram" in sys.argv:
        print(build_workflow().get_graph().draw_mermaid())
    else:
        asyncio.run(run_brief(sys.argv[1] if len(sys.argv) > 1 else "BASF"))