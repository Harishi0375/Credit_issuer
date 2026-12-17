"""Node: pause the graph for a person to approve or reject the draft."""
from langgraph.types import interrupt

from src.graphs.state import BriefState


def human_review(state: BriefState) -> dict:
    # interrupt() stops the graph here and hands this payload to whoever runs it.
    # When the run is resumed with Command(resume=decision), interrupt() returns that decision.
    decision = interrupt({"issuer": state["issuer"], "brief": state["brief"],
                          "bonds": state["bonds"], "problems": state["problems"]})
    return {"approved": bool(decision.get("approved")), "feedback": decision.get("feedback", "")}