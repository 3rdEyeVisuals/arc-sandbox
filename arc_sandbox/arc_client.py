"""
arc_client.py - Transport interface for the arc_sandbox bridge.

Today this client routes every call to the in-process LocalSimEngine.
When the real ARC-AGI-3 API becomes available, swap the implementations
of start_puzzle / step / quit_session to hit the network endpoint and
the agent layer never needs to change.

The client is a thin facade over the engine. It also owns "active
session" state so the agent layer can call step() without having to
track session IDs itself, which is friendly for an LLM agent emitting
sequential tool blocks.
"""

from __future__ import annotations

import logging
from typing import List, Optional, Tuple

from arc_sandbox.game_state import (
    Action,
    Observation,
    Session,
    SessionStatus,
)
from arc_sandbox.local_sim.engine import get_engine
from arc_sandbox.local_sim.puzzle_library import (
    list_puzzles,
    resolve_puzzle_name,
)

logger = logging.getLogger(__name__)


class ArcClient:
    """Facade over the local sim (or, eventually, the real ARC-AGI-3 API)."""

    def __init__(self) -> None:
        self._active_session_id: Optional[str] = None

    # ------------------------------------------------------------------
    # Session lifecycle
    # ------------------------------------------------------------------

    def start_puzzle(
        self,
        puzzle: str = "random",
        seed: Optional[int] = None,
        max_turns: int = 100,
    ) -> Tuple[Session, Observation]:
        """Start a new puzzle session.

        Returns (session, initial_observation). Raises ValueError on
        unknown puzzle name (after random resolution).
        """
        if puzzle not in ("random",) and puzzle not in list_puzzles():
            known = ", ".join(list_puzzles())
            raise ValueError(
                f"Unknown puzzle {puzzle!r}. Known: random, {known}"
            )

        engine = get_engine()
        session = engine.new_session(puzzle, seed=seed, max_turns=max_turns)
        self._active_session_id = session.session_id
        initial_obs = session.observations[-1]
        logger.info(
            f"[ARC CLIENT] Started session={session.session_id} "
            f"puzzle={session.puzzle} seed={session.seed}"
        )
        return session, initial_obs

    def step(self, action: Action) -> Observation:
        """Apply one action to the active session.

        Raises RuntimeError if no session is active.
        """
        if self._active_session_id is None:
            raise RuntimeError(
                "No active arc session. Start one with start_puzzle()."
            )
        engine = get_engine()
        obs = engine.step(self._active_session_id, action)
        return obs

    def quit_session(self) -> Optional[Session]:
        """End the active session. Returns the terminal Session, or None
        if nothing was active."""
        if self._active_session_id is None:
            return None
        engine = get_engine()
        session = engine.quit_session(self._active_session_id)
        self._active_session_id = None
        return session

    # ------------------------------------------------------------------
    # Inspection
    # ------------------------------------------------------------------

    def has_active_session(self) -> bool:
        if self._active_session_id is None:
            return False
        engine = get_engine()
        session = engine.get_session(self._active_session_id)
        return session is not None and not session.is_terminal()

    def active_session(self) -> Optional[Session]:
        if self._active_session_id is None:
            return None
        return get_engine().get_session(self._active_session_id)

    def known_puzzles(self) -> List[str]:
        return list_puzzles()

    def resolve_puzzle(self, name: str) -> str:
        return resolve_puzzle_name(name)


_client_singleton: Optional[ArcClient] = None


def get_arc_client() -> ArcClient:
    global _client_singleton
    if _client_singleton is None:
        _client_singleton = ArcClient()
    return _client_singleton
