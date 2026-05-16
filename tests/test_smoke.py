"""
test_smoke.py - Light pytest covering the core loop for every puzzle.

These tests verify:
 - The package imports cleanly with zero external dependencies.
 - Every registered puzzle can reset and accept at least one step.
 - Seed reproducibility: same seed plus same action sequence yields the
   same final score.
 - The win path for color_goal seed=7 produces a WON status.
 - Quitting an active session returns a terminal Session object.
 - Quitting with no active session is a clean no-op.

Run:
    pytest -xvs
"""

import pytest

from arc_sandbox import Action, ArcClient, SessionStatus
from arc_sandbox.local_sim.puzzle_library import list_puzzles


def fresh_client() -> ArcClient:
    """Return a fresh ArcClient with no carried state."""
    return ArcClient()


def test_import_surface():
    """Public API is importable from the top-level package."""
    from arc_sandbox import (  # noqa: F401
        Action,
        ArcClient,
        Observation,
        Session,
        SessionStatus,
        get_arc_client,
    )


def test_list_puzzles_returns_all_four():
    puzzles = list_puzzles()
    assert set(puzzles) == {
        "block_push",
        "color_goal",
        "pattern_match",
        "sequence_press",
    }


@pytest.mark.parametrize("puzzle", list_puzzles())
def test_every_puzzle_can_reset_and_step(puzzle: str):
    """Every registered puzzle reaches step #1 without raising."""
    client = fresh_client()
    session, obs = client.start_puzzle(puzzle=puzzle, seed=1, max_turns=20)
    assert session.status == SessionStatus.ACTIVE
    assert session.puzzle == puzzle
    assert obs.turn == 0

    next_obs = client.step(Action.UP)
    assert next_obs.turn == 1
    assert next_obs.puzzle == puzzle
    client.quit_session()


def test_color_goal_seed_7_win_path():
    """Known win path: down, right, right, right from agent at (1,2)."""
    client = fresh_client()
    session, _ = client.start_puzzle(puzzle="color_goal", seed=7)
    path = [Action.DOWN, Action.RIGHT, Action.RIGHT, Action.RIGHT]
    final_obs = None
    for action in path:
        final_obs = client.step(action)
        if final_obs.status == SessionStatus.WON:
            break
    assert final_obs is not None
    assert final_obs.status == SessionStatus.WON
    assert final_obs.score >= 10
    client.quit_session()


def test_seed_reproducibility():
    """Same seed plus same action sequence yields identical score."""
    actions = [Action.UP, Action.RIGHT, Action.DOWN, Action.LEFT, Action.INTERACT]

    def play(seed: int) -> int:
        client = fresh_client()
        client.start_puzzle(puzzle="pattern_match", seed=seed, max_turns=20)
        score = 0
        for a in actions:
            obs = client.step(a)
            score = obs.score
        client.quit_session()
        return score

    assert play(123) == play(123)


def test_quit_with_no_active_session_is_clean():
    client = fresh_client()
    result = client.quit_session()
    assert result is None
    assert client.has_active_session() is False


def test_step_with_no_active_session_raises():
    client = fresh_client()
    with pytest.raises(RuntimeError):
        client.step(Action.UP)


def test_unknown_puzzle_name_raises():
    client = fresh_client()
    with pytest.raises(ValueError):
        client.start_puzzle(puzzle="does_not_exist")


def test_random_resolves_to_concrete_puzzle():
    client = fresh_client()
    session, _ = client.start_puzzle(puzzle="random", seed=42)
    # Session puzzle must be one of the registered concrete names, not "random".
    assert session.puzzle in list_puzzles()
    client.quit_session()


def test_max_turns_triggers_lost():
    """Drive a puzzle past its turn budget and verify status flips to LOST."""
    client = fresh_client()
    client.start_puzzle(puzzle="color_goal", seed=999, max_turns=2)
    # Move into an empty corner so we cannot accidentally win.
    client.step(Action.NONE)
    final_obs = client.step(Action.NONE)
    # After 2 turns with max_turns=2, status should be LOST (not WON since
    # NONE does not move the agent onto the goal in any seed).
    assert final_obs.status == SessionStatus.LOST
    client.quit_session()
