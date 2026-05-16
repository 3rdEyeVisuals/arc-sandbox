"""
color_goal - Reach the hidden goal-colored cell.

Mechanic (hidden from agent):
    A small grid contains an agent token (color 2), an empty background
    (color 0), and exactly one goal cell. The goal cell's color is
    chosen per-seed from {3, 4, 5, 6, 7, 8, 9} so the agent cannot just
    memorize "green wins." It has to deduce by experiment which colored
    cell yields the score increase when touched.

Score signal:
    +0 every step on background.
    +10 step ONTO the goal cell (terminal win, status = WON).
    -1 attempted move off-grid (clamps, no movement, slight cost).
"""

from __future__ import annotations

import random
from typing import List

from arc_sandbox.game_state import Action, Observation, SessionStatus


GRID_SIZE = 8
AGENT_COLOR = 2
BACKGROUND = 0
GOAL_COLOR_POOL = [3, 4, 5, 6, 7, 8, 9]


class ColorGoalPuzzle:
    name = "color_goal"

    def __init__(self) -> None:
        self.size = GRID_SIZE
        self.agent_row = 0
        self.agent_col = 0
        self.goal_row = 0
        self.goal_col = 0
        self.goal_color = 3
        self.score = 0
        self.won = False
        self._rng = random.Random()

    def reset(self, seed: int) -> Observation:
        self._rng.seed(seed)
        size = self.size

        # Place agent and goal on distinct cells.
        cells = [(r, c) for r in range(size) for c in range(size)]
        self._rng.shuffle(cells)
        self.agent_row, self.agent_col = cells[0]
        self.goal_row, self.goal_col = cells[1]
        self.goal_color = self._rng.choice(GOAL_COLOR_POOL)
        self.score = 0
        self.won = False

        return self._observation(score_delta=0, status=SessionStatus.ACTIVE)

    def step(self, action: Action) -> Observation:
        if self.won:
            return self._observation(score_delta=0, status=SessionStatus.WON)

        prior_score = self.score
        moved = self._apply_movement(action)

        if not moved and action in (
            Action.UP,
            Action.DOWN,
            Action.LEFT,
            Action.RIGHT,
        ):
            # Tried to move off-grid; small cost.
            self.score -= 1

        # Win check: agent landed on goal cell.
        status = SessionStatus.ACTIVE
        if (self.agent_row, self.agent_col) == (self.goal_row, self.goal_col):
            self.score += 10
            self.won = True
            status = SessionStatus.WON

        return self._observation(
            score_delta=self.score - prior_score,
            status=status,
        )

    def win_condition_description(self) -> str:
        return (
            f"Step the agent onto the goal cell of color {self.goal_color}. "
            "Touching the wrong color does nothing; landing on the goal wins."
        )

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _apply_movement(self, action: Action) -> bool:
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
            return False  # interact / none do nothing in this puzzle

        new_r = self.agent_row + dr
        new_c = self.agent_col + dc
        if 0 <= new_r < self.size and 0 <= new_c < self.size:
            self.agent_row = new_r
            self.agent_col = new_c
            return True
        return False

    def _render_grid(self) -> List[List[int]]:
        grid = [[BACKGROUND for _ in range(self.size)] for _ in range(self.size)]
        # Goal first so the agent token paints over it if same cell.
        grid[self.goal_row][self.goal_col] = self.goal_color
        grid[self.agent_row][self.agent_col] = AGENT_COLOR
        return grid

    def _observation(self, score_delta: int, status: SessionStatus) -> Observation:
        return Observation(
            grid=self._render_grid(),
            score=self.score,
            score_delta=score_delta,
            turn=0,  # engine stamps
            max_turns=0,  # engine stamps
            status=status,
            puzzle=self.name,
            hint="",
        )
