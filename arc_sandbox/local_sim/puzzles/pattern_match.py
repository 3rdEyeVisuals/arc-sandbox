"""
pattern_match - Recreate a target pattern shown briefly, then hidden.

Mechanic (hidden from agent):
    Turn 0: a small 3x3 target pattern is shown in the top-left corner
    of the grid (color codes 0 or 3). Turns 1-3 the pattern is still
    visible; from turn 4 on it disappears. The agent then has to
    reproduce the same pattern in the bottom-right 3x3 region by
    moving onto a cell and using INTERACT to toggle it between 0 and 3.

    Movement: UP/DOWN/LEFT/RIGHT move the agent token (color 2).
    INTERACT: toggle the current cell between 0 and 3 (only within
              the response region, otherwise no-op).

Score signal:
    +0 every move.
    +1 every cell of the response region that matches the target.
    -1 every cell that does not match.
    Score is recomputed each step from the current response region, so
    "fixing" a wrong cell visibly bumps the score.

    WIN when all 9 response cells match the target.
"""

from __future__ import annotations

import random
from typing import List

from arc_sandbox.game_state import Action, Observation, SessionStatus


GRID_SIZE = 8
AGENT_COLOR = 2
BACKGROUND = 0
PAINT_COLOR = 3
PATTERN_SIDE = 3
TARGET_VISIBLE_TURNS = 3  # Turn 0 is reset; pattern hides from step 4 onward
TARGET_ORIGIN = (0, 0)
RESPONSE_ORIGIN = (GRID_SIZE - PATTERN_SIDE, GRID_SIZE - PATTERN_SIDE)


class PatternMatchPuzzle:
    name = "pattern_match"

    def __init__(self) -> None:
        self.size = GRID_SIZE
        self.agent_row = GRID_SIZE // 2
        self.agent_col = GRID_SIZE // 2
        self.target: List[List[int]] = [
            [BACKGROUND for _ in range(PATTERN_SIDE)] for _ in range(PATTERN_SIDE)
        ]
        self.response: List[List[int]] = [
            [BACKGROUND for _ in range(PATTERN_SIDE)] for _ in range(PATTERN_SIDE)
        ]
        self.turns_taken = 0
        self.score = 0
        self.won = False
        self._rng = random.Random()

    def reset(self, seed: int) -> Observation:
        self._rng.seed(seed)
        self.turns_taken = 0
        self.score = 0
        self.won = False
        self.agent_row = self.size // 2
        self.agent_col = self.size // 2
        # Generate a non-trivial target (at least 3 painted cells, at most 7)
        cells = [(r, c) for r in range(PATTERN_SIDE) for c in range(PATTERN_SIDE)]
        painted_count = self._rng.randint(3, 7)
        painted = set(self._rng.sample(cells, painted_count))
        self.target = [
            [
                PAINT_COLOR if (r, c) in painted else BACKGROUND
                for c in range(PATTERN_SIDE)
            ]
            for r in range(PATTERN_SIDE)
        ]
        self.response = [
            [BACKGROUND for _ in range(PATTERN_SIDE)] for _ in range(PATTERN_SIDE)
        ]
        return self._observation(score_delta=0, status=SessionStatus.ACTIVE)

    def step(self, action: Action) -> Observation:
        if self.won:
            return self._observation(score_delta=0, status=SessionStatus.WON)

        prior_score = self.score
        self.turns_taken += 1

        if action == Action.INTERACT:
            self._toggle_response_cell()
        else:
            self._apply_movement(action)

        # Recompute score from response vs target.
        self.score = self._compute_score()

        status = SessionStatus.ACTIVE
        if self._is_match():
            self.won = True
            status = SessionStatus.WON

        return self._observation(
            score_delta=self.score - prior_score,
            status=status,
        )

    def win_condition_description(self) -> str:
        return (
            "Memorize the 3x3 target shown in the top-left for the first "
            f"{TARGET_VISIBLE_TURNS} steps, then recreate it in the bottom-right "
            "3x3 region by stepping onto each cell and using INTERACT to toggle "
            "it between empty and painted."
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

    def _toggle_response_cell(self) -> None:
        r0, c0 = RESPONSE_ORIGIN
        rr = self.agent_row - r0
        cc = self.agent_col - c0
        if 0 <= rr < PATTERN_SIDE and 0 <= cc < PATTERN_SIDE:
            self.response[rr][cc] = (
                PAINT_COLOR if self.response[rr][cc] == BACKGROUND else BACKGROUND
            )

    def _compute_score(self) -> int:
        score = 0
        for r in range(PATTERN_SIDE):
            for c in range(PATTERN_SIDE):
                if self.response[r][c] == self.target[r][c]:
                    score += 1
                else:
                    score -= 1
        return score

    def _is_match(self) -> bool:
        for r in range(PATTERN_SIDE):
            for c in range(PATTERN_SIDE):
                if self.response[r][c] != self.target[r][c]:
                    return False
        return True

    def _render_grid(self) -> List[List[int]]:
        grid = [[BACKGROUND for _ in range(self.size)] for _ in range(self.size)]

        # Target region visible only for the first TARGET_VISIBLE_TURNS steps.
        if self.turns_taken <= TARGET_VISIBLE_TURNS:
            r0, c0 = TARGET_ORIGIN
            for r in range(PATTERN_SIDE):
                for c in range(PATTERN_SIDE):
                    grid[r0 + r][c0 + c] = self.target[r][c]

        # Response region always visible.
        r0, c0 = RESPONSE_ORIGIN
        for r in range(PATTERN_SIDE):
            for c in range(PATTERN_SIDE):
                grid[r0 + r][c0 + c] = self.response[r][c]

        # Agent token painted last so it always shows on top.
        grid[self.agent_row][self.agent_col] = AGENT_COLOR
        return grid

    def _observation(self, score_delta: int, status: SessionStatus) -> Observation:
        hint = ""
        if self.turns_taken == TARGET_VISIBLE_TURNS + 1:
            hint = "target pattern hidden"
        return Observation(
            grid=self._render_grid(),
            score=self.score,
            score_delta=score_delta,
            turn=0,
            max_turns=0,
            status=status,
            puzzle=self.name,
            hint=hint,
        )
