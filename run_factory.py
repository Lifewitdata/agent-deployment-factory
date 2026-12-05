"""Run the factory for one client pack.

Usage:
    .venv/bin/python run_factory.py --pack data/bluebird-travel
    .venv/bin/python run_factory.py --pack data/harbour-library

Prints the brief, the plan, the eval scores and the report path.
Exits with code 1 if the eval gate failed and the build was not deployed.
"""

from __future__ import annotations

import argparse
import logging
import sys

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

from factory.graph import run_factory  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Agent Deployment Factory.")
    parser.add_argument("--pack", required=True, help="Path to a client pack, e.g. data/bluebird-travel")
    args = parser.parse_args()

    final = run_factory(args.pack)
    brief = final["brief"]
    eval_result = final["eval_result"]
    print()
    print(f"Client: {brief['client']}  |  domain: {brief['domain']}")
    print(f"Docs: {len(brief['doc_files'])} files, {brief['doc_chars']} characters")
    print(f"Tables: {', '.join(t['name'] + ' (' + str(t['rows']) + ' rows)' for t in brief['tables'])}")
    print(f"Topics: {', '.join(brief['topics'])}")
    print(f"Chunks indexed: {final.get('chunk_count')}")
    print(f"Tool smoke test passed: {final.get('tools_ok')}")
    print(f"Eval: {eval_result['questions_asked']} questions, "
          f"faithfulness {eval_result['mean_faithfulness']}, "
          f"relevance {eval_result['mean_relevance']}, "
          f"gate passed: {eval_result['passed']}")
    print(f"Retries used: {final.get('retries', 0)}")
    print(f"Deployed: {final.get('deployed')}")
    print(f"Report: {final.get('report_path')}")
    return 0 if final.get("deployed") else 1


if __name__ == "__main__":
    sys.exit(main())
