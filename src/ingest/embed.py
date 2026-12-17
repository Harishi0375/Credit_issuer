"""Full ingestion: parse, chunk, embed in batches, save to data/store/chunks.json."""
import json
import time

from src import config
from src.ingest.chunk import make_chunks
from src.ingest.parse import parse_all
from src.llm import get_embeddings


def embed_chunks(chunks: list[dict]) -> list[dict]:
    model = get_embeddings()
    for start in range(0, len(chunks), config.EMBED_BATCH_SIZE):
        batch = chunks[start:start + config.EMBED_BATCH_SIZE]
        vectors = model.embed_documents([c["text"] for c in batch])
        for chunk, vector in zip(batch, vectors):
            chunk["embedding"] = vector
        done = start + len(batch)
        print(f"embedded {done}/{len(chunks)}")
        if done < len(chunks):
            time.sleep(config.EMBED_PAUSE_SECONDS)   # stay inside the free-tier rate limit
    return chunks


def save_chunks(chunks: list[dict]) -> None:
    config.STORE_DIR.mkdir(parents=True, exist_ok=True)
    config.CHUNKS_PATH.write_text(json.dumps(chunks))


def load_chunks() -> list[dict]:
    return json.loads(config.CHUNKS_PATH.read_text())


if __name__ == "__main__":
    chunks = make_chunks(parse_all())
    n_tables = sum(c["kind"] == "table" for c in chunks)
    print(f"{len(chunks)} chunks ({n_tables} table chunks)")
    save_chunks(embed_chunks(chunks))
    print(f"saved to {config.CHUNKS_PATH}")