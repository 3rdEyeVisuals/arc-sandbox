"""
frame_encoder.py - Render an Observation as compact text for agent context.

The encoder is intentionally minimal: a grid of digits 0-9, one row per
line, no separators. Anything else (score, turn, status) is rendered as
plain key:value lines above the grid. This matches the ARC corpus shape
(numeric color codes) and is cheap for an LLM to parse without burning
tokens on visual chrome.
"""

from __future__ import annotations

from arc_sandbox.game_state import Observation


def encode_grid(grid):
    """Render a 2D color-code grid as one line per row, digits joined.

    Each cell is rendered as one ASCII character: 0-9 for valid color
    codes, "X" for anything out-of-range. Negative values are clamped
    to "X" as well.
    """
    if not grid:
        return "(empty grid)"
    lines = []
    for row in grid:
        chars = []
        for c in row:
            try:
                v = int(c)
            except (TypeError, ValueError):
                chars.append("X")
                continue
            if 0 <= v <= 9:
                chars.append(str(v))
            else:
                chars.append("X")
        lines.append("".join(chars))
    return "\n".join(lines)


def encode_observation(obs: Observation) -> str:
    """
    Render an Observation as a compact text block.

    Shape:
        puzzle: color_goal
        turn: 3/100
        status: active
        score: 0
        score_delta: 0
        grid:
        0000050
        0001000
        0000000
        ...

    The grid lives at the bottom so the agent's eye lands on it after
    reading the meta lines.
    """
    rows, cols = obs.grid_shape()
    lines = [
        f"puzzle: {obs.puzzle}",
        f"turn: {obs.turn}/{obs.max_turns}",
        f"status: {obs.status.value}",
        f"score: {obs.score}",
        f"score_delta: {obs.score_delta:+d}" if obs.score_delta else "score_delta: 0",
        f"grid_shape: {rows}x{cols}",
    ]
    if obs.hint:
        lines.append(f"hint: {obs.hint}")
    lines.append("grid:")
    lines.append(encode_grid(obs.grid))
    return "\n".join(lines)


def encode_grid_for_log(grid) -> str:
    """Variant used by replay savers; identical to encode_grid today."""
    return encode_grid(grid)
