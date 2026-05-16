"""
block_push - Sokoban-style: push all blocks onto their colored targets.

Mechanic (hidden from agent):
    Grid contains the agent (color 2), 2 blocks (color 4), 2 targets
    (color 5), and walls (color 1) at the border. Moving UP/DOWN/LEFT/RIGHT
    moves the agent one cell. If the next cell holds a block, the block
    is pushed one cell further (only if the cell behind the block is
    empty: not a wall, not another block). Walls and out-of-bounds block
    movement entirely.

Score signal:
    Each block on a target scores +5. Score is recomputed each step from
    block positions, so pushing a block off its target visibly drops the
    score by 5 and back on visibly bumps it by 5.

    WIN when both blocks sit on a target simultaneously.
"""

from __future__ import annotations

import random
from typing import List, Set, Tuple

from arc_sandbox.game_state import Action, Observation, SessionStatus


GRID_SIZE = 7
AGENT_COLOR = 2
BACKGROUND = 0
WALL_COLOR = 1
BLOCK_COLOR = 4
TARGET_COLOR = 5
BLOCK_ON_TARGET_COLOR = 8  # combined paint when block sits on target
NUM_BLOCKS = 2


class BlockPushPuzzle:
    name = "block_push"

    def __init__(self) -> None:
        self.size = GRID_SIZE
        self.agent_row = 0
        self.agent_col = 0
        self.blocks: List[Tuple[int, int]] = []
        self.targets: Set[Tuple[int, int]] = set()
        self.score = 0
        self.won = False
        self._rng = random.Random()

    def reset(self, seed: int) -> Observation:
        self._rng.seed(seed)
        self.score = 0
        self.won = False

        # Interior cells (excluding the wall border).
        interior = [
            (r, c)
            for r in range(1, self.size - 1)
            for c in range(1, self.size - 1)
        ]
        self._rng.shuffle(interior)

        # Take first 5: 1 agent, 2 blocks, 2 targets.
        self.agent_row, self.agent_col = interior[0]
        self.blocks = [interior[1], interior[2]]
        self.targets = {interior[3], interior[4]}

        return self._observation(score_delta=0, status=SessionStatus.ACTIVE)

    def step(self, action: Action) -> Observation:
        if self.won:
            return self._observation(score_delta=0, status=SessionStatus.WON)

        prior_score = self.score
        self._apply_action(action)
        self.score = self._compute_score()

        status = SessionStatus.ACTIVE
        if self._is_solved():
            self.won = True
            status = SessionStatus.WON

        return self._observation(
            score_delta=self.score - prior_score,
            status=status,
        )

    def win_condition_description(self) -> str:
        return (
            "Push both blocks (color 4) onto the target squares (color 5). "
            "Walls (color 1) and grid edges block movement; you cannot pull, "
            "only push."
        )

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _apply_action(self, action: Action) -> None:
        if action not in (Action.UP, Action.DOWN, Action.LEFT, Action.RIGHT):
            return  # interact / none do nothing in this puzzle

        dr, dc = 0, 0
        if action == Action.UP:
            dr = -1
        elif action == Action.DOWN:
            dr = 1
        elif action == Action.LEFT:
            dc = -1
        elif action == Action.RIGHT:
            dc = 1

        new_r = self.agent_row + dr
        new_c = self.agent_col + dc
        if not self._is_walkable(new_r, new_c):
            return  # bumped a wall / edge

        # If a block is in the way, try to push it.
        if (new_r, new_c) in self.blocks:
            beyond_r = new_r + dr
            beyond_c = new_c + dc
            if not self._is_walkable(beyond_r, beyond_c):
                return  # cannot push (wall, edge, or another block behind)
            if (beyond_r, beyond_c) in self.blocks:
                return  # block-on-block, no push
            # Move the block.
            idx = self.blocks.index((new_r, new_c))
            self.blocks[idx] = (beyond_r, beyond_c)

        # Move the agent.
        self.agent_row = new_r
        self.agent_col = new_c

    def _is_walkable(self, r: int, c: int) -> bool:
        # Border cells are walls.
        if r <= 0 or r >= self.size - 1 or c <= 0 or c >= self.size - 1:
            return False
        return True

    def _compute_score(self) -> int:
        on_target = sum(1 for b in self.blocks if b in self.targets)
        return on_target * 5

    def _is_solved(self) -> bool:
        return all(b in self.targets for b in self.blocks)

    def _render_grid(self) -> List[List[int]]:
        grid = [[BACKGROUND for _ in range(self.size)] for _ in range(self.size)]

        # Wall border.
        for i in range(self.size):
            grid[0][i] = WALL_COLOR
            grid[self.size - 1][i] = WALL_COLOR
            grid[i][0] = WALL_COLOR
            grid[i][self.size - 1] = WALL_COLOR

        # Targets.
        for (r, c) in self.targets:
            grid[r][c] = TARGET_COLOR

        # Blocks (paint over target with combined color if on target).
        for (r, c) in self.blocks:
            if (r, c) in self.targets:
                grid[r][c] = BLOCK_ON_TARGET_COLOR
            else:
                grid[r][c] = BLOCK_COLOR

        # Agent paints over everything except blocks/walls; agent on target
        # is fine to render (target underneath is still set in state).
        if (
            (self.agent_row, self.agent_col) not in self.blocks
            and self._is_walkable(self.agent_row, self.agent_col)
        ):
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
