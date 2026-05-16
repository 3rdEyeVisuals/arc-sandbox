"""
game_state.py - Dataclass contracts for the arc_sandbox bridge.

These shapes are the wire format between the local sim engine and the
arc_client transport. When the real ARC-AGI-3 API lands, the client
swaps to a network transport but the dataclasses stay the same, so
agent code never notices.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Tuple


# ASCII-safe action vocabulary. Agent code normalizes any natural-English
# variants to one of these enum values before sending to the engine.
class Action(str, Enum):
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"
    INTERACT = "interact"
    NONE = "none"


# Lifecycle of a single puzzle session.
#   ACTIVE      Game in progress, more turns expected.
#   WON         Win condition satisfied. Final score recorded.
#   LOST        Turn budget exhausted before win condition. Final score recorded.
#   QUIT        Caller ended the session voluntarily.
#   NOT_STARTED No session has ever been created.
class SessionStatus(str, Enum):
    NOT_STARTED = "not_started"
    ACTIVE = "active"
    WON = "won"
    LOST = "lost"
    QUIT = "quit"


# A single perceptual frame returned to the agent after every step.
#
# `grid` is a 2D list of integers in 0-9, ARC-color encoded. The agent's
# token (if any) is rendered as a color value picked by the puzzle.
# `hint` is reserved for puzzles that want to emit sparse env signals
# (e.g. a "target shown" flash); most puzzles leave it empty.
@dataclass
class Observation:
    grid: List[List[int]]
    score: int
    score_delta: int
    turn: int
    max_turns: int
    status: SessionStatus
    puzzle: str
    hint: str = ""

    def grid_shape(self) -> Tuple[int, int]:
        if not self.grid:
            return (0, 0)
        return (len(self.grid), len(self.grid[0]) if self.grid[0] else 0)


# Full session state. The engine owns the canonical copy; the client
# returns Observation snapshots derived from it. Action history is kept
# so post-game review and replay analysis can reflect on what was tried.
@dataclass
class Session:
    session_id: str
    puzzle: str
    seed: int
    status: SessionStatus = SessionStatus.NOT_STARTED
    turn: int = 0
    max_turns: int = 100
    score: int = 0
    actions: List[str] = field(default_factory=list)
    observations: List[Observation] = field(default_factory=list)
    started_at: Optional[str] = None
    ended_at: Optional[str] = None
    win_condition: str = ""  # Hidden from agent; surfaced post-game.

    def is_terminal(self) -> bool:
        return self.status in (
            SessionStatus.WON,
            SessionStatus.LOST,
            SessionStatus.QUIT,
        )
