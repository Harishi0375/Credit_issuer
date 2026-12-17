"""Read each report page by page. Tables come out as markdown tables, the rest as plain text."""
import argparse
import re

import pdfplumber

from src import config


def clean_cell(cell) -> str:
    """Empty cells become '', line breaks inside a cell become spaces, pipes are replaced."""
    return (cell or "").replace("\n", " ").replace("|", "/").strip()


def rows_to_markdown(rows: list[list]) -> str:
    """Turn pdfplumber's rows into a markdown table. The first row is used as the header."""
    rows = [[clean_cell(c) for c in row] for row in rows]
    rows = [r for r in rows if any(r)]                  # drop completely empty rows
    if len(rows) < 2:                                    # one row isn't a useful table
        return ""
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]   # give every row the same length
    header, body = rows[0], rows[1:]
    lines = ["| " + " | ".join(header) + " |",
             "|" + " --- |" * width]
    lines += ["| " + " | ".join(r) + " |" for r in body]
    return "\n".join(lines)


def title_above(page, table_top: float) -> str:
    """The last line of text just above a table, which is usually its title."""
    if table_top < 5:
        return ""
    region = page.crop((0, max(0, table_top - 40), page.width, table_top))
    lines = [line.strip() for line in (region.extract_text() or "").splitlines() if line.strip()]
    return lines[-1] if lines else ""


def outside(obj, boxes) -> bool:
    """True if a character lies outside every table, so table text isn't read twice."""
    for x0, top, x1, bottom in boxes:
        if obj["x0"] >= x0 and obj["x1"] <= x1 and obj["top"] >= top and obj["bottom"] <= bottom:
            return False
    return True

def has_labels(rows: list[list]) -> bool:
    """A real financial table has text labels in its first column. A table of only
    numbers means the detector cut the labels off."""
    first = [clean_cell(r[0]) for r in rows if r and clean_cell(r[0])]
    with_letters = [c for c in first if re.search(r"[A-Za-z]", c)]
    return bool(first) and len(with_letters) >= len(first) / 2


def layout_text(page) -> str:
    """Page text with each row kept on one line; gaps of 2+ spaces become ' | ',
    so a label and its numbers stay together."""
    lines = []
    for line in (page.extract_text(layout=True) or "").splitlines():
        line = line.strip()
        if line:
            lines.append(re.sub(r" {2,}", " | ", line))
    return "\n".join(lines)

def parse_report(report: dict) -> list[dict]:
    """All blocks of one report: one 'text' block per page, one 'table' block per table.
    Pages where table detection lost the row labels are read in layout mode instead."""
    meta = {"issuer": report["issuer"], "doc_type": report["doc_type"],
            "period": report["period"], "source": report["file"]}
    blocks = []
    with pdfplumber.open(config.REPORTS_DIR / report["file"]) as pdf:
        for page_no, page in enumerate(pdf.pages, start=1):
            tables = page.find_tables()
            boxes = [t.bbox for t in tables]

            # Quality check: if any detected table lost its labels, don't trust the
            # detector on this page. Read the whole page in layout mode instead.
            if any(not has_labels(t.extract()) for t in tables):
                text = layout_text(page)
                if text:
                    blocks.append({**meta, "page": page_no, "kind": "text",
                                   "layout": True, "text": text})
                continue

            for i, table in enumerate(tables, start=1):
                markdown = rows_to_markdown(table.extract())
                if markdown:
                    blocks.append({**meta, "page": page_no, "kind": "table", "table_no": i,
                                   "title": title_above(page, table.bbox[1]), "text": markdown})

            text_only = page.filter(
                lambda obj: obj.get("object_type") != "char" or outside(obj, boxes))
            text = (text_only.extract_text() or "").strip()
            if text:
                blocks.append({**meta, "page": page_no, "kind": "text", "text": text})
    return blocks


def parse_all() -> list[dict]:
    """Blocks from every report listed in config.REPORTS."""
    blocks = []
    for report in config.REPORTS:
        blocks.extend(parse_report(report))
    return blocks


if __name__ == "__main__":
    # Inspection tool: see what the parser found, overall or on one page
    parser = argparse.ArgumentParser(description="Inspect what the parser finds.")
    parser.add_argument("--issuer", help="only this issuer, for example BASF")
    parser.add_argument("--page", type=int, help="print every block on this page")
    args = parser.parse_args()

    for report in config.REPORTS:
        if args.issuer and report["issuer"].lower() != args.issuer.lower():
            continue
        blocks = parse_report(report)
        n_tables = sum(b["kind"] == "table" for b in blocks)
        print(f"{report['issuer']}: {len(blocks)} blocks, {n_tables} tables")
        if args.page:
            for b in blocks:
                if b["page"] == args.page:
                    print(f"\n--- page {b['page']} | {b['kind']} | {b.get('title', '')}")
                    print(b["text"][:1500])