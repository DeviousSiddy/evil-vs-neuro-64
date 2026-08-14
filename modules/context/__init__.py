"""Context module: decision-support text for the twins (plan 07 D6)."""

from .generator import (
    build_facts,
    query_history,
    render,
    polish,
    action_name,
    label_interact,
)

__all__ = ["build_facts", "query_history", "render", "polish", "action_name", "label_interact"]
