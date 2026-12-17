"""Entry point with a plain-code router: a standard brief, or an open question.
  python -m src.main brief BASF
  python -m src.main ask "Why did the spread on BASF's 2032 bond widen?" """
import argparse
import asyncio

from src.graphs.brief_workflow import run_brief
from src.graphs.open_questions import run_question


def main() -> None:
    parser = argparse.ArgumentParser(description="Credit research assistant")
    modes = parser.add_subparsers(dest="mode", required=True)
    modes.add_parser("brief", help="standard issuer brief").add_argument("issuer")
    modes.add_parser("ask", help="open question").add_argument("question")
    args = parser.parse_args()

    # The router: the user's choice decides the path. No model is needed for this decision.
    if args.mode == "brief":
        asyncio.run(run_brief(args.issuer))
    else:
        asyncio.run(run_question(args.question))


if __name__ == "__main__":
    main()