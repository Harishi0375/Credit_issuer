"""Node: save the approved brief with an audit trail of what it was based on."""
import json
from datetime import datetime, timezone

from src import config
from src.graphs.state import BriefState


def save(state: BriefState) -> dict:
    record = {
        "issuer": state["issuer"],
        "brief": state["brief"],
        "bonds": state["bonds"],              # numbers come from market data, never from the model
        "audit": {
            "approved_by_human": True,
            "saved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "market_data_as_of": config.AS_OF_DATE,
            "sources": [r["file"] for r in config.REPORTS if r["issuer"] == state["issuer"]],
            "models": {"chat": config.CHAT_MODEL, "backup": config.BACKUP_MODEL,
                       "embeddings": config.EMBED_MODEL},
            "drafts": state["revisions"],
            "unresolved_check_problems": state["problems"],
        },
    }
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = config.OUTPUT_DIR / f"{state['issuer'].lower()}_brief.json"
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False))
    print(f"[save] {path}")
    return {}