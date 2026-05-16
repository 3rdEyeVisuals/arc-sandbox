"""
arc_sandbox - Local ARC-AGI-3-style interactive puzzle environment.

A self-contained sandbox shaped like the ARC-AGI-3 interaction pattern:
drop an agent into a small 2D grid, no instructions, no goal text, infer
mechanics and objective from action-observation pairs and a turn-by-turn
score delta.

Layout:
    arc_client.py          Transport interface. Today points at local_sim;
                           a future flag will point it at the real
                           ARC-AGI-3 API when one is published.
    game_state.py          Observation, Action, Session dataclasses.
    frame_encoder.py       Compact text encoder for ARC-style digit grids.
    local_sim/
        engine.py          Turn loop, scoring, win detection.
        puzzle_library.py  Puzzle registry + selection.
        puzzles/           One file per puzzle (hidden mechanic each).
"""

from arc_sandbox.arc_client import ArcClient, get_arc_client
from arc_sandbox.game_state import Action, Observation, Session, SessionStatus

__all__ = [
    "ArcClient",
    "get_arc_client",
    "Action",
    "Observation",
    "Session",
    "SessionStatus",
]

__version__ = "0.1.0"
