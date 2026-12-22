"""Per-PC model choice: the newer model ids that passed their test, laid over the config (user 2026-12-22).

config/ keeps the fallback ids. tools/check_models.py --update writes {"<ai>": {"<config id>": "<newer id>"}}
to the main checkout's _out/ai_watch/model_choice.json, so every worktree dispatches the same models.
Delete the file (or one line of it) to go back to the config. MICE_MODEL_CHOICE points at another file.
"""
import json
import os
from pathlib import Path

from .worktrees import main_worktree


def path(repo=None):
    env = os.environ.get("MICE_MODEL_CHOICE")
    if env:
        return Path(env)
    repo = Path(repo) if repo else Path(__file__).resolve().parents[2]
    return main_worktree(repo) / "_out" / "ai_watch" / "model_choice.json"


def load(repo=None):
    try:
        data = json.loads(path(repo).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def swap(node, mapping):
    """A copy of node with every string value that is a mapped id replaced."""
    if isinstance(node, dict):
        return {k: swap(v, mapping) for k, v in node.items()}
    if isinstance(node, list):
        return [swap(v, mapping) for v in node]
    return mapping.get(node, node) if isinstance(node, str) else node


def apply(provider, node, repo=None):
    mapping = load(repo).get(provider) or {}
    return swap(node, mapping) if mapping else node
