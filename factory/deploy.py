"""Deployment: write the report that proves what was built.

The report is the handover a forward-deployed engineer gives the
client: what was found, what was built, the eval scores, and how to run
the API. If the eval gate failed, the report says so in plain words
and the API is not marked as deployed.
"""

from __future__ import annotations

from pathlib import Path


def write_report(state: dict) -> Path:
    brief = state["brief"]
    eval_result = state["eval_result"]
    out_dir = Path("deployments") / state["client"]
    out_dir.mkdir(parents=True, exist_ok=True)
    report = out_dir / "report.md"
    lines = [
        f"# Deployment report - {state['client']}",
        "",
        f"Domain found: {brief['domain']}",
        f"Docs indexed: {len(brief['doc_files'])} files, {brief['doc_chars']} characters, "
        f"{state.get('chunk_count', '?')} chunks",
        "",
        "## Tables",
        "",
    ]
    for table in brief["tables"]:
        lines.append(f"- {table['name']}: {table['rows']} rows, columns: {', '.join(table['columns'])}")
    lines += [
        "",
        "## Topics found",
        "",
        ", ".join(brief["topics"]),
        "",
        "## Gaps found in the client pack",
        "",
    ]
    lines += [f"- {gap}" for gap in brief["gaps"]] or ["- none"]
    lines += [
        "",
        "## Tools built",
        "",
        "- lookup_table: search the client's structured table",
        "- create_ticket: make a structured support ticket",
        f"- tool smoke test passed: {state.get('tools_ok')}",
        "",
        "## Eval (golden questions generated from the docs)",
        "",
        f"- questions asked: {eval_result['questions_asked']}",
        f"- mean faithfulness: {eval_result['mean_faithfulness']} (floor {eval_result['floor']})",
        f"- mean relevance: {eval_result['mean_relevance']}",
        f"- gate passed: {eval_result['passed']}",
        "",
        "## How to run the API",
        "",
        "```bash",
        "FACTORY_API_KEY=demo-key-change-me CLIENT_PACK=data/"
        f"{state['client']} .venv/bin/uvicorn app.main:app --port 8000",
        "```",
        "",
        "Then call POST /ask with header X-API-Key set to the same key.",
        "",
    ]
    if eval_result["passed"]:
        lines.append("Status: DEPLOYED - the eval gate passed.")
    else:
        lines.append("Status: NOT DEPLOYED - the eval gate failed. Do not ship this build.")
    report.write_text("\n".join(lines), encoding="utf-8")
    return report
