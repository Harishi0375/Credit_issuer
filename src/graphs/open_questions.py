"""Open questions as a fixed pipeline of agents. Wiring only.
  retrieval agent (search -> judge -> search again if needed) -> calculation agent -> writer
The order is fixed in code; the models only decide within their own step.
Run: python -m src.graphs.open_questions "Why did the spread on BASF's 2032 bond widen?" """
import asyncio
import sys

from langgraph.graph import END, START, StateGraph

from src.agents.calculation_agent import calculate
from src.agents.retrieval_agent import after_judge, find_issuers, judge, retrieve
from src.graphs.state import QuestionState
from src.nodes.write_answer import write_answer


def build_open_questions():
    g = StateGraph(QuestionState)
    g.add_node("retrieve", retrieve)
    g.add_node("judge", judge)
    g.add_node("calculate", calculate)
    g.add_node("write_answer", write_answer)

    g.add_edge(START, "retrieve")
    g.add_edge("retrieve", "judge")
    g.add_conditional_edges("judge", after_judge, ["retrieve", "calculate"])   # the corrective loop
    g.add_edge("calculate", "write_answer")
    g.add_edge("write_answer", END)
    return g.compile()


def initial_state(question: str) -> QuestionState:
    return {"question": question, "issuers": find_issuers(question), "query": question,
            "queries_tried": [], "attempts": 0, "seen_ids": [], "evidence": "",
            "evidence_ok": False, "missing": "", "market_findings": "", "answer": "", "warnings": []}


async def run_question(question: str) -> dict:
    result = await build_open_questions().ainvoke(initial_state(question), {"recursion_limit": 20})
    print("\n===== ANSWER =====\n" + result["answer"])
    print(f"\n(searched {result['attempts']} time(s): " + "; ".join(result["queries_tried"]) + ")")
    if result["warnings"]:
        print("\n===== WARNINGS =====\n" + "\n".join(result["warnings"]))
    return result


if __name__ == "__main__":
    if "--diagram" in sys.argv:
        print(build_open_questions().get_graph().draw_mermaid())
    else:
        asyncio.run(run_question(" ".join(sys.argv[1:]) or "Why did the spread on BASF's 2032 bond widen?"))
