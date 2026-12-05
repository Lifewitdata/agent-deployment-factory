"""Tests for the LangGraph workflow: order, loop-back, and deployment."""

from pathlib import Path

import factory.graph as graph_mod
from factory.graph import _route_after_eval, run_factory
from factory.models import EvalResult


def test_routing_pass_goes_to_deploy():
    assert _route_after_eval({"eval_result": {"passed": True}, "retries": 0}) == "deploy"


def test_routing_first_failure_retries():
    assert _route_after_eval({"eval_result": {"passed": False}, "retries": 0}) == "retry"


def test_routing_second_failure_gives_up():
    assert _route_after_eval({"eval_result": {"passed": False}, "retries": 1}) == "give_up"


def test_factory_runs_end_to_end_and_deploys(tmp_path, monkeypatch):
    monkeypatch.chdir(Path(__file__).resolve().parent.parent)
    final = run_factory("data/bluebird-travel")
    assert final["deployed"] is True
    assert final["eval_result"]["passed"] is True
    assert final["tools_ok"] is True
    report = Path(final["report_path"])
    assert report.exists()
    text = report.read_text(encoding="utf-8")
    assert "DEPLOYED" in text
    assert "mean faithfulness" in text


def test_factory_that_fails_twice_writes_not_deployed(monkeypatch):
    """Force the eval to fail and check the factory stops without deploying."""
    monkeypatch.chdir(Path(__file__).resolve().parent.parent)
    failing = EvalResult(client="bluebird-travel", questions_asked=8,
                         mean_faithfulness=0.1, mean_relevance=0.1,
                         floor=0.6, passed=False, scores=[])
    with monkeypatch.context() as patch:
        patch.setattr(graph_mod, "run_eval", lambda *a, **k: failing)
        final = run_factory("data/bluebird-travel")
    assert final["deployed"] is False
    assert final["retries"] == 1
    report = Path(final["report_path"])
    assert report.exists()
    assert "NOT DEPLOYED" in report.read_text(encoding="utf-8")
    # Restore the good report by running the real factory again.
    final = run_factory("data/bluebird-travel")
    assert final["deployed"] is True
