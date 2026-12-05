"""The LangGraph workflow that runs the whole factory.

Steps, in order:
  discover -> plan -> build_index -> build_tools -> generate_eval
  -> test_eval -> (pass: deploy | fail once: build_index again with a
  wider retrieval | fail twice: write a NOT DEPLOYED report and stop)
  -> end

Every node is a plain Python function that reads and writes the shared
state. The graph is the part that decides the order and the loop back,
so the flow is visible in one place instead of hidden in nested ifs.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TypedDict

from langgraph.graph import END, StateGraph

from . import deploy as deploy_mod
from .discovery import discover
from .eval import DEFAULT_FLOOR, run_eval
from .rag import build_index
from .tools import lookup_table

logger = logging.getLogger("factory.graph")


class FactoryState(TypedDict, total=False):
    pack_dir: str
    client: str
    brief: dict
    plan: list[str]
    chunk_count: int
    top_k: int
    retries: int
    eval_result: dict
    tools_ok: bool
    deployed: bool
    report_path: str
    error: str


def _node_discover(state: FactoryState) -> FactoryState:
    brief = discover(state["pack_dir"])
    logger.info("discovered %s: domain=%s, %d docs, %d tables",
                brief.client, brief.domain, len(brief.doc_files), len(brief.tables))
    return {"client": brief.client, "brief": brief.model_dump()}


def _node_plan(state: FactoryState) -> FactoryState:
    brief = state["brief"]
    plan = [
        f"Build a RAG index over {len(brief['doc_files'])} docs",
        f"Add a lookup tool over {brief['tables'][0]['name']} ({brief['tables'][0]['rows']} rows)"
        if brief["tables"] else "No lookup table found, ticket tool only",
        "Add a structured ticket tool",
        f"Generate {len(brief['doc_files']) * 2} golden eval questions",
        f"Run the eval gate (faithfulness floor {DEFAULT_FLOOR})",
        "Write the deployment report",
    ]
    return {"plan": plan}


def _node_build_index(state: FactoryState) -> FactoryState:
    top_k = state.get("top_k", 3)
    index, chunk_count = build_index(state["pack_dir"])
    # The index is kept in a module-level store so later nodes and the
    # API can use it without passing a large object through the graph.
    _STORE[state["client"]] = index
    logger.info("index built: %d chunks", chunk_count)
    return {"chunk_count": chunk_count, "top_k": top_k}


def _node_build_tools(state: FactoryState) -> FactoryState:
    brief = state["brief"]
    probe = "London" if brief["domain"] == "travel" else "Hunger Games"
    result = lookup_table(state["pack_dir"], probe)
    ok = bool(result.get("ok")) and bool(result.get("matches"))
    logger.info("tool smoke test (%s): ok=%s", probe, ok)
    return {"tools_ok": ok}


def _node_generate_eval(state: FactoryState) -> FactoryState:
    return {}  # questions are generated inside run_eval; kept as its own step for clarity


def _node_test_eval(state: FactoryState) -> FactoryState:
    index = _STORE[state["client"]]
    result = run_eval(index, state["pack_dir"], top_k=state.get("top_k", 3))
    logger.info("eval: faithfulness=%.4f relevance=%.4f passed=%s",
                result.mean_faithfulness, result.mean_relevance, result.passed)
    return {"eval_result": result.model_dump()}


def _node_deploy(state: FactoryState) -> FactoryState:
    report_path = deploy_mod.write_report(state)
    return {"deployed": True, "report_path": str(report_path)}


def _node_fail(state: FactoryState) -> FactoryState:
    """Eval failed twice: write the report saying NOT DEPLOYED, and stop."""
    report_path = deploy_mod.write_report(state)
    logger.warning("eval gate failed twice, build NOT deployed: %s", report_path)
    return {"deployed": False, "report_path": str(report_path)}


def _route_after_eval(state: FactoryState) -> str:
    if state["eval_result"]["passed"]:
        return "deploy"
    if state.get("retries", 0) < 1:
        return "retry"
    return "give_up"


def _node_retry(state: FactoryState) -> FactoryState:
    return {"retries": state.get("retries", 0) + 1, "top_k": 5}


def build_graph():
    graph = StateGraph(FactoryState)
    graph.add_node("discover", _node_discover)
    graph.add_node("plan", _node_plan)
    graph.add_node("build_index", _node_build_index)
    graph.add_node("build_tools", _node_build_tools)
    graph.add_node("generate_eval", _node_generate_eval)
    graph.add_node("test_eval", _node_test_eval)
    graph.add_node("deploy", _node_deploy)
    graph.add_node("fail", _node_fail)
    graph.add_node("retry", _node_retry)
    graph.set_entry_point("discover")
    graph.add_edge("discover", "plan")
    graph.add_edge("plan", "build_index")
    graph.add_edge("build_index", "build_tools")
    graph.add_edge("build_tools", "generate_eval")
    graph.add_edge("generate_eval", "test_eval")
    graph.add_conditional_edges("test_eval", _route_after_eval,
                                {"deploy": "deploy", "retry": "retry", "give_up": "fail"})
    graph.add_edge("retry", "build_index")
    graph.add_edge("deploy", END)
    graph.add_edge("fail", END)
    return graph.compile()


_STORE: dict[str, object] = {}


def get_index(client: str):
    return _STORE.get(client)


def run_factory(pack_dir: str | Path) -> dict:
    """Run the full factory for one client pack. Returns the final state."""
    app = build_graph()
    initial: FactoryState = {
        "pack_dir": str(pack_dir),
        "client": Path(pack_dir).name,
        "top_k": 3,
        "retries": 0,
        "deployed": False,
    }
    final = app.invoke(initial)
    return dict(final)
