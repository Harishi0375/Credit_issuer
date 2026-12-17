"""Formats search results for a model: every chunk labelled with its source, so pages can be cited."""


def format_chunks(results: list[dict]) -> str:
    """Turn search results into text for the model, each chunk labelled [issuer, period, page]."""
    return "\n\n".join(f"[{r['issuer']} {r['period']}, page {r['page']}]\n{r['text']}"
                       for r in results)
