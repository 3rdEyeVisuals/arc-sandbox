"""
sequence_press - Press buttons in the hidden correct order.

Mechanic (hidden from agent):
    The grid contains 4 colored buttons (colors 6, 7, 8, 9) at fixed
    positions plus the agent (color 2) that can walk to any of them and
    INTERACT to "press" the button under it. A hidden sequence of length
    3 is chosen per-seed from those four buttons (without replacement).

    Pressing the next-correct button: +5 score, button briefly flashes
        on the next observation (color flashes to 5 for one step then
        returns).
    Pressing a wrong button: -2 score, full progress resets.
    Pressing the final correct button completes the sequence: +10 bonus
        and the game is WON.

Score signal:
    Step on background: 0.
    INTERACT not on a button: 0.
    INTERACT on a button: -2 wrong, +5 right, +10 if final.
"""

from __future__ import annotations

import random
from typing import List, Tuple

from arc_sandbox.game_state import Action, Observation, SessionStatus


GRID_SIZE = 7
AGENT_COLOR = 2
BACKGROUND = 0
BUTTON_COLORS = [6, 7, 8, 9]
SEQUENCE_LENGTH = 3
FLASH_COLOR = 5  # what a freshly-correct button shows for one frame


class SequencePressPuzzle:
    name = "sequence_press"

    def __init__(self) -> None:
        self.size = GRID_SIZE
        self.agent_row = GRID_SIZE // 2
        self.agent_col = GRID_SIZE // 2
        self.button_positions: List[Tuple[int, int, int]] = []  # (row, col, color)
        self.sequence: List[int] = []  # ordered list of correct button colors
        self.progress = 0  # how many sequence steps satisfied so far
        self.score = 0
        self.won = False
        self._flash_color: int = 0  # which color is currently flashing (0 = none)
        self._rng = random.Random()

    def reset(self, seed: int) -> Observation:
        self._rng.seed(seed)
        self.progress = 0
        self.score = 0
        self.won = False
        self._flash_color = 0
        self.agent_row = self.size // 2
        self.agent_col = self.size // 2

        # Place 4 buttons at the corners of an inner box.
        corners = [(1, 1), (1, self.size - 2), (self.size - 2, 1), (self.size - 2, self.size - 2)]
        colors = list(BUTTON_COLORS)
        self._rng.shuffle(colors)  # local copy; module-level list stays clean
        self.button_positions = [
            (corners[i][0], corners[i][1], colors[i]) for i in range(4)
        ]

        # Hidden sequence: 3 distinct button colors in chosen order.
        self.sequence = self._rng.sample(colors, SEQUENCE_LENGTH)
        return self._observation(score_delta=0, status=SessionStatus.ACTIVE)

    def step(self, action: Action) -> Observation:
        if self.won:
            return self._observation(score_delta=0, status=SessionStatus.WON)

        prior_score = self.score
        self._flash_color = 0  # clear any flash from prior frame

        if action == Action.INTERACT:
            self._handle_press()
        else:
            self._apply_movement(action)

        status = SessionStatus.WON if self.won else SessionStatus.ACTIVE
        return self._observation(
            score_delta=self.score - prior_score,
            status=status,
        )

    def win_condition_description(self) -> str:
        return (
            "Press the four corner buttons in the correct hidden sequence "
            f"(length {SEQUENCE_LENGTH}). The sequence is: "
            f"{self.sequence}. Right press flashes the button; wrong press "
            "resets progress."
        )

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _apply_movement(self, action: Action) -> None:
        dr, dc = 0, 0
        if action == Action.UP:
            dr = -1
        elif action == Action.DOWN:
            dr = 1
        elif action == Action.LEFT:
            dc = -1
        elif action == Action.RIGHT:
            dc = 1
        else:
            return
        new_r = self.agent_row + dr
        new_c = self.agent_col + dc
        if 0 <= new_r < self.size and 0 <= new_c < self.size:
            self.agent_row = new_r
            self.agent_col = new_c

    def _button_under_agent(self):
        for (r, c, color) in self.button_positions:
            if (r, c) == (self.agent_row, self.agent_col):
                return color
        return None

    def _handle_press(self) -> None:
        color = self._button_under_agent()
        if color is None:
            return  # INTERACT off-button: no-op
        expected = self.sequence[self.progress]
        if color == expected:
            self.progress += 1
            self.score += 5
            self._flash_color = color
            if self.progress >= len(self.sequence):
                self.score += 10
                self.won = True
        else:
            self.score -= 2
            self.progress = 0

    def _render_grid(self) -> List[List[int]]:
        grid = [[BACKGROUND for _ in range(self.size)] for _ in range(self.size)]
        for (r, c, color) in self.button_positions:
            grid[r][c] = FLASH_COLOR if color == self._flash_color else color
        grid[self.agent_row][self.agent_col] = AGENT_COLOR
        return grid

    def _observation(self, score_delta: int, status: SessionStatus) -> Observation:
        return Observation(
            grid=self._render_grid(),
            score=self.score,
            score_delta=score_delta,
            turn=0,
            max_turns=0,
            status=status,
            puzzle=self.name,
            hint="",
        )
