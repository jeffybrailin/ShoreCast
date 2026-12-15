"""Compatibility wrapper. The coastal crew in agents.crew is the orchestrator."""
from agents.crew import answer, run_crew

__all__ = ["answer", "run_crew", "get_graph"]


def get_graph():
    raise RuntimeError("Use agents.crew.run_crew. The mode-switch graph has been retired.")
