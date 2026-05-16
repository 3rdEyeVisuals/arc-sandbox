"""
engine.py - Local sim engine for the arc_sandbox bridge.

Owns Session state. One engine instance per Python process is enough;
sessions are keyed by session_id so multiple games can coexist if a
future caller wants that. Today only one active session is expected.
"""

from __future__ import annotations

import logging
import secrets
from datetime import datetime, timezone
from typing import Dict, Optional


def _utc_now_iso() -> str:
    """Timezone-aware ISO timestamp. Replaces deprecated datetime.utcnow()."""
    return datetime.now(timezone.utc).isoformat()


def _utc_now_compact() -> str:
    """Compact UTC stamp suitable for session_id construction."""
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

from arc_sandbox.game_state import (
    Action,
    Observation,
    Session,
    SessionStatus,
)

logger = logging.getLogger(__name__)


# Puzzle protocol (informal):
#   reset(seed) -> Observation
#   step(action: Action) -> Observation
#   win_condition_description() -> str (revealed only post-game)
#
# Puzzle classes hold their own internal state. The engine wraps them in
# a Session and stamps turn/score/status before returning Observations.


class LocalSimEngine:
    """In-process simulator. Holds one or more active sessions."""

    def __init__(self) -> None:
        self._sessions: Dict[str, Session] = {}
        self._puzzles: Dict[str, object] = {}  # session_id -> puzzle instance
        self._latest_session_id: Optional[str] = None

    def new_session(
        self,
        puzzle_name: str,
        seed: Optional[int] = None,
        max_turns: int = 100,
    ) -> Session:
        from arc_sandbox.local_sim.puzzle_library import (
            load_puzzle,
            resolve_puzzle_name,
        )

        if seed is None:
            seed = secrets.randbits(31)

        # Resolve "random" to a concrete puzzle name BEFORE lookup so the
        # session and observations record the actual puzzle being played.
        puzzle_name = resolve_puzzle_name(puzzle_name)

        puzzle_cls = load_puzzle(puzzle_name)
        if puzzle_cls is None:
            raise ValueError(f"Unknown puzzle: {puzzle_name!r}")

        puzzle = puzzle_cls()
        initial_obs = puzzle.reset(seed)

        session_id = f"arc_{_utc_now_compact()}_{seed:08x}"
        session = Session(
            session_id=session_id,
            puzzle=puzzle_name,
            seed=seed,
            status=SessionStatus.ACTIVE,
            turn=0,
            max_turns=max_turns,
            score=0,
            started_at=_utc_now_iso(),
            win_condition=getattr(
                puzzle, "win_condition_description", lambda: ""
            )(),
        )

        # Stamp the first observation with session metadata
        initial_obs.turn = 0
        initial_obs.max_turns = max_turns
        initial_obs.status = SessionStatus.ACTIVE
        initial_obs.puzzle = puzzle_name
        initial_obs.score = 0
        initial_obs.score_delta = 0
        session.observations.append(initial_obs)

        self._sessions[session_id] = session
        self._puzzles[session_id] = puzzle
        self._latest_session_id = session_id

        logger.info(
            f"[ARC ENGINE] New session {session_id} puzzle={puzzle_name} seed={seed}"
        )
        return session

    def step(self, session_id: str, action: Action) -> Observation:
        session = self._sessions.get(session_id)
        puzzle = self._puzzles.get(session_id)
        if session is None or puzzle is None:
            raise KeyError(f"Unknown session: {session_id!r}")

        if session.is_terminal():
            # Return the last observation unchanged; caller should quit.
            last = session.observations[-1] if session.observations else None
            if last is not None:
                return last
            raise RuntimeError(
                f"Session {session_id!r} is terminal but has no recorded observations"
            )

        prior_score = session.score
        obs = puzzle.step(action)

        # Stamp session-managed fields.
        session.turn += 1
        session.score = obs.score  # puzzle owns absolute score
        obs.score_delta = obs.score - prior_score
        obs.turn = session.turn
        obs.max_turns = session.max_turns
        obs.puzzle = session.puzzle

        # Determine terminal status.
        if obs.status == SessionStatus.WON:
            session.status = SessionStatus.WON
            session.ended_at = _utc_now_iso()
        elif session.turn >= session.max_turns:
            session.status = SessionStatus.LOST
            obs.status = SessionStatus.LOST
            session.ended_at = _utc_now_iso()
        else:
            session.status = SessionStatus.ACTIVE
            obs.status = SessionStatus.ACTIVE

        session.actions.append(action.value)
        session.observations.append(obs)
        return obs

    def quit_session(self, session_id: str) -> Session:
        session = self._sessions.get(session_id)
        if session is None:
            raise KeyError(f"Unknown session: {session_id!r}")
        if not session.is_terminal():
            session.status = SessionStatus.QUIT
            session.ended_at = _utc_now_iso()
        return session

    def get_session(self, session_id: str) -> Optional[Session]:
        return self._sessions.get(session_id)

    def latest_session(self) -> Optional[Session]:
        if self._latest_session_id is None:
            return None
        return self._sessions.get(self._latest_session_id)


_engine_singleton: Optional[LocalSimEngine] = None


def get_engine() -> LocalSimEngine:
    global _engine_singleton
    if _engine_singleton is None:
        _engine_singleton = LocalSimEngine()
    return _engine_singleton
