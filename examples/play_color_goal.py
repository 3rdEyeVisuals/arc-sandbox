"""
play_color_goal.py - Scripted walkthrough of the color_goal puzzle.

Demonstrates the full start / step / quit loop. Uses a fixed seed so
the agent and goal positions are deterministic, then walks a hardcoded
path to the goal cell to show the win signal.

Run from a fresh clone (no install needed):
    python examples/play_color_goal.py

Or after `pip install -e .` from the repo root:
    python examples/play_color_goal.py
"""

# Allow this file to be run directly from a fresh clone before install.
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from arc_sandbox import Action, get_arc_client  # noqa: E402
from arc_sandbox.frame_encoder import encode_observation  # noqa: E402


def main() -> int:
    client = get_arc_client()

    print("=" * 60)
    print("Known puzzles:", client.known_puzzles())
    print("=" * 60)

    # Start with a fixed seed so the walkthrough is reproducible.
    session, obs = client.start_puzzle(puzzle="color_goal", seed=7)
    print(f"\nSession: {session.session_id}")
    print(f"Puzzle:  {session.puzzle}")
    print(f"Seed:    {session.seed}\n")

    print("Initial observation:")
    print(encode_observation(obs))
    print()

    # With seed=7 the agent lands at (1, 2) and the goal at (2, 5).
    # Walk down once, then right three times.
    path = [Action.DOWN, Action.RIGHT, Action.RIGHT, Action.RIGHT]

    for step in path:
        obs = client.step(step)
        print(
            f"action={step.value:<10} "
            f"turn={obs.turn:>3} "
            f"score={obs.score:>4} "
            f"delta={obs.score_delta:+d} "
            f"status={obs.status.value}"
        )
        if obs.status.value in ("won", "lost"):
            break

    print("\nFinal frame:")
    print(encode_observation(obs))

    final = client.quit_session()
    print(
        f"\nFinal session status: {final.status.value} | "
        f"score: {final.score} | turns: {final.turn}"
    )
    print(f"Win condition (revealed post-game): {final.win_condition}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
