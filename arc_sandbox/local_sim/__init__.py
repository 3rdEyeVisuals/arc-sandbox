"""
local_sim - In-process puzzle simulator with ARC-AGI-3 interaction shape.

The engine owns Session state. Each puzzle module exposes a class
implementing the Puzzle protocol (reset / step / win_check). The library
maps puzzle names to puzzle classes.
"""

from arc_sandbox.local_sim.engine import LocalSimEngine, get_engine
from arc_sandbox.local_sim.puzzle_library import (
    list_puzzles,
    load_puzzle,
    resolve_puzzle_name,
)

__all__ = [
    "LocalSimEngine",
    "get_engine",
    "list_puzzles",
    "load_puzzle",
    "resolve_puzzle_name",
]
