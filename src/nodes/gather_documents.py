"""Node: search the issuer's reports for every fixed brief topic. Plain code, no model."""
from src import config
from src.graphs.state import BriefState
from src.retrieval.search import get_index
from src.tools.documents import format_chunks


def gather_documents(state: BriefState) -> dict:
    index = get_index()
    sections = []
    for topic in config.BRIEF_TOPICS:
        results = index.search(topic, issuer=state["issuer"])
        sections.append(f"### {topic}\n{format_chunks(results)}")
    print(f"[gather_documents] {len(config.BRIEF_TOPICS)} topics searched")
    return {"evidence": "\n\n".join(sections)}