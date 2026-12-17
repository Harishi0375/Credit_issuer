# Credit Research Agent

An agent system for credit analysis. It reads company quarterly reports and bond market data, writes a structured credit brief with a page citation for every key figure, checks the figures in code, and stops for human approval before saving.

Built with LangGraph, LangChain, MCP and Gemini. Covers two issuers: BASF (Q3 2026) and Siemens (Q4 FY2026).

## What it does

**Standard brief** (`brief <issuer>`): a fixed LangGraph workflow.

```mermaid
flowchart LR
    S([start]) --> D[gather documents]
    S --> M[gather market data]
    D --> W[write brief]
    M --> W
    W --> C[check figures]
    C -- problems found --> W
    C -- passed --> H[human review]
    H -- approve --> SV[save with audit trail]
    H -- reject with feedback --> W
    SV --> E([end])
```

- Evidence from the reports and bond analytics from market data are gathered in parallel.
- The brief is written with one model call using structured output (Pydantic schema).
- Code checks compare every key figure with its cited page and recalculate the bond analytics independently. Failed checks send the draft back to the writer (up to 3 revisions).
- A person approves or rejects the draft (LangGraph `interrupt`). Approved briefs are saved as JSON with an audit trail.

**Ad hoc questions** (`ask "<question>"`): a fixed pipeline of agents. The order is set in code; each model only decides within its own step.

```mermaid
flowchart LR
    S([start]) --> R[retrieve]
    R --> J{judge evidence}
    J -- missing: rewrite query --> R
    J -- enough, or 3 attempts --> C[calculation agent]
    C --> W[write answer]
    W --> E([end])
```

- **Retrieval agent (corrective RAG):** searches the reports, then a small model judges whether the passages contain what the question needs. If not, it says what is missing and rewrites the query, and the search runs again, up to 3 attempts. Code stops the loop early if the model repeats a query it already tried. Anything still missing is passed on, so the answer can say it wasn't found.
- **Calculation agent:** a stronger model decides which MCP market-data tools the question needs (bonds, price history, benchmark yields, yield and spread) and calls them. It never calculates itself; the bond maths runs in the MCP server.
- **Writer:** one model call that answers only from the report evidence and the tool results. A code check flags every number in the answer that does not appear in that evidence.

The issuer is detected from the question in plain code, and search is filtered to that issuer.

## Retrieval pipeline

- **Parsing:** pdfplumber. If a detected table loses its row labels, the page falls back to layout-preserving text so labels stay next to their numbers.
- **Chunking:** 1,000 characters with 150 overlap. Tables are split by rows with the header repeated. Each chunk carries a header with company, report and page.
- **Embeddings:** Gemini `gemini-embedding-001`, one vector per chunk, stored in a JSON vector store.
- **Search:** issuer filter first, then BM25 and embedding similarity combined by reciprocal rank fusion.

## Evaluation

16 hand-checked questions, 14 with a known source page. Each run is saved in `eval/results/` so changes can be compared.

| Search mode | Correct page (before → after) | Correct answer (before → after) |
|---|---|---|
| Keyword (BM25) | 12/14 → 13/14 | 10/14 → 12/14 |
| Embedding | 13/14 → 14/14 | 11/14 → 14/14 |
| Hybrid | 13/14 → 14/14 | 11/14 → 14/14 |

The evaluation exposed a parsing error on a Siemens page, where a ratio was matched with the previous year's column. The layout fallback in the parser fixed it.

## Market data and MCP

A read-only SQLite database holds bonds, weekly prices and benchmark yields. An MCP server (FastMCP) exposes four tools: `list_bonds`, `price_history`, `benchmark_yield` and `bond_analytics` (yield to maturity, interpolated benchmark yield and spread in basis points). Calculations use an explicit as-of date to avoid look-ahead.

**Note:** the bond prices and yields are invented demo data, not real market data.

## Setup

Requirements: Docker and a Google Gemini API key.

```bash
git clone <this repo>
cd <repo>
cp .env.example .env          # then add your GOOGLE_API_KEY
docker compose up -d --build
docker compose exec agent bash
```

Download the two reports from the companies' investor relations pages and save them as:

```
data/reports/basf_q3_2026.pdf
data/reports/siemens_q4_fy2026.pdf
```

Inside the container:

```bash
python -m src.finance.database    # build the market database
python -m src.ingest.embed        # parse, chunk and embed the reports
python -m eval.run_eval           # run the retrieval evaluation
```

## Usage

```bash
python -m src.main brief BASF
python -m src.main ask "What is BASF's net debt and how wide is the spread on its 2032 bond?"

# print the workflow graphs (Mermaid)
python -m src.graphs.brief_workflow --diagram
python -m src.graphs.open_questions --diagram
```

## Project structure

```
src/
  config.py          paths, models, chunking and workflow settings
  llm.py             chat and embedding models with fallback
  schema.py          Pydantic schema of the brief
  ingest/            PDF parsing, chunking, embedding
  retrieval/         hybrid search
  finance/           bond maths and the SQLite market database
  mcp_server/        MCP server with the market data tools
  tools/             MCP client and the document search tool
  nodes/             workflow steps (gather, write, check, review, save)
  agents/            retrieval agent (corrective RAG) and calculation agent
  graphs/            LangGraph workflows and state
  main.py            command line entry point
eval/                evaluation questions and runner
```

## Security

- The API key is read from `.env`, which is excluded from Git and from the Docker image.
- The container runs as a non-root user with all capabilities dropped, `no-new-privileges` and a memory limit.
- Database access is read-only with parameterised queries.

## Limitations and next steps

- Two issuers and one report each; the bond data is demo data.
- Text statements in the summary and outlook are not yet checked against the sources; only the key figures and bond numbers are.
- The retrieval evaluation covers single searches; the corrective loop for ad hoc questions does not have its own evaluation set yet.
- Planned: a larger evaluation across more issuers and report layouts.