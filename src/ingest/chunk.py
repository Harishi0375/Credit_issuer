"""Turn parsed blocks into chunks. Text is split by size; tables stay whole,
or are split by rows with the header repeated in every piece."""
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src import config

META_KEYS = ("issuer", "doc_type", "period", "source", "page")


def meta(block: dict) -> dict:
    return {k: block[k] for k in META_KEYS}


def context_header(c: dict) -> str:
    """A short line at the top of every chunk saying where it comes from."""
    return f"[{c['issuer']} {c['period']} {c['doc_type'].replace('_', ' ')}, page {c['page']}]"


def split_text(block: dict) -> list[dict]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=config.CHUNK_SIZE,
                                              chunk_overlap=config.CHUNK_OVERLAP)
    return [{**meta(block), "kind": "text", "text": piece}
            for piece in splitter.split_text(block["text"])]


def split_table(block: dict) -> list[dict]:
    lines = block["text"].split("\n")
    header, rows = lines[:2], lines[2:]               # header row + '---' row
    pieces, current = [], []
    for row in rows:
        if current and len("\n".join(header + current + [row])) > config.TABLE_MAX_CHARS:
            pieces.append(current)
            current = []
        current.append(row)
    pieces.append(current)

    chunks = []
    for n, piece in enumerate(pieces, start=1):
        label = f"Table: {block.get('title') or 'untitled'}"
        if len(pieces) > 1:
            label += f" (part {n} of {len(pieces)})"
        chunks.append({**meta(block), "kind": "table", "title": block.get("title", ""),
                       "text": label + "\n" + "\n".join(header + piece)})
    return chunks


def make_chunks(blocks: list[dict]) -> list[dict]:
    chunks = []
    for block in blocks:
        chunks.extend(split_table(block) if block["kind"] == "table" else split_text(block))
    for i, c in enumerate(chunks):
        c["id"] = f"{c['issuer']}-p{c['page']}-{i}"
        c["text"] = context_header(c) + "\n" + c["text"]
    return chunks