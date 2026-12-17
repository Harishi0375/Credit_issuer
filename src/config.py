"""All settings in one place. Other files import from here, never hard-code values."""
from pathlib import Path

from dotenv import load_dotenv

# Project root = the folder above src/  (inside Docker this is /work)
ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")  # harmless in Docker (env_file already loads it), useful outside it

# ---------- Paths ----------
DATA_DIR = ROOT / "data"
REPORTS_DIR = DATA_DIR / "reports"
MARKET_DIR = DATA_DIR / "market"
STORE_DIR = DATA_DIR / "store"
EVAL_DIR = ROOT / "eval"

BONDS_CSV = MARKET_DIR / "bonds.csv"
CHUNKS_PATH = STORE_DIR / "chunks.json"   # chunk text + metadata + embedding

# ---------- Documents ----------
# Metadata for each report. It is attached to every chunk, so search can filter by issuer
# and every answer can say exactly which document and page a figure came from.
REPORTS = [
    {"file": "basf_q3_2026.pdf", "issuer": "BASF",
     "doc_type": "quarterly_report", "period": "Q3 2026"},
    {"file": "siemens_q4_fy2026.pdf", "issuer": "Siemens",
     "doc_type": "quarterly_report", "period": "Q4 FY2026"},
]

# ---------- Models ----------
CHAT_MODEL = "gemini-3.8-flash"
BACKUP_MODEL = "gemini-3.5-flash-lite"
EMBED_MODEL = "models/gemini-embedding-001"
TEMPERATURE = None         # consistent answers; see note in BUILD_NOTES
TIMEOUT = 300            # seconds before a call is abandoned
MAX_RETRIES = 2          # automatic retries on errors like 503 and 429

# ---------- Chunking and embedding ----------
CHUNK_SIZE = 1000        # characters per text chunk (tables are kept whole instead)
CHUNK_OVERLAP = 150
TABLE_MAX_CHARS = 4000   # bigger tables are split by rows, repeating the header row
EMBED_BATCH_SIZE = 90
EMBED_PAUSE_SECONDS = 65

# ---------- Search ----------
SEARCH_K = 5             # chunks returned per search

# ---------- Market data (demo) ----------
MARKET_DB = MARKET_DIR / "market.db"
AS_OF_DATE = "2026-12-07"   # date of the prices in bonds.csv

BENCHMARK_YIELDS = {1: 1.90, 2: 2.00, 3: 2.10, 4: 2.20, 5: 2.30,
                    6: 2.40, 7: 2.50, 8: 2.55, 9: 2.65, 10: 2.70}


# ---------- Standard brief ----------
BRIEF_TOPICS = ["free cash flow", "net income", "net debt", "outlook", "risks"]
MAX_REVISIONS = 3
OUTPUT_DIR = ROOT / "reports"

# ---------- Open questions ----------
RETRIEVAL_MODEL = BACKUP_MODEL   # judging passages and rewriting a query is a simple task: smaller model
CALC_MODEL = CHAT_MODEL          # choosing and calling market-data tools: stronger model
MAX_RETRIEVAL_ATTEMPTS = 3       # searches before the retrieval agent reports what it couldn't find
