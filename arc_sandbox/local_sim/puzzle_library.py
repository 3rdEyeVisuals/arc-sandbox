"""
puzzle_library.py - Registry of available puzzles.

Add a new puzzle by:
    1. Writing the class in arc_sandbox/local_sim/puzzles/<name>.py
    2. Importing it below and registering in PUZZLES.

The protocol each class must implement:
    reset(seed: int) -> Observation
    step(action: Action) -> Observation
    win_condition_description() -> str
"""

from __future__ import annotations

import random
from typing import Dict, List, Optional, Type

from arc_sandbox.local_sim.puzzles.block_push import BlockPushPuzzle
from arc_sandbox.local_sim.puzzles.color_goal import ColorGoalPuzzle
from arc_sandbox.local_sim.puzzles.pattern_match import PatternMatchPuzzle
from arc_sandbox.local_sim.puzzles.sequence_press import SequencePressPuzzle


PUZZLES: Dict[str, Type] = {
    "color_goal": ColorGoalPuzzle,
    "pattern_match": PatternMatchPuzzle,
    "sequence_press": SequencePressPuzzle,
    "block_push": BlockPushPuzzle,
}


def list_puzzles() -> List[str]:
    return sorted(PUZZLES.keys())


def resolve_puzzle_name(name: str) -> str:
    """Convert "random" to a concrete puzzle name; otherwise pass through."""
    if name == "random":
        return random.choice(list_puzzles())
    return name


def load_puzzle(name: str) -> Optional[Type]:
    """Return the puzzle class for `name`, or None if unknown.

    Callers must resolve "random" via resolve_puzzle_name() first if they
    want a specific concrete puzzle; passing "random" here returns None
    so unrecognized names always fail loudly.
    """
    return PUZZLES.get(name)
