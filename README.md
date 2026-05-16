# arc-sandbox

A self-contained Python sandbox shaped like the [ARC-AGI-3](https://arcprize.org) interaction pattern. Drop an agent into a small colored grid with no instructions, hidden mechanics, and score-delta feedback. Four original puzzles for practicing hypothesis-driven exploration. Stdlib only, transport-swappable for the real API later.

---

## What this is

Drop your agent into a small colored grid. No tutorial, no goal text, no reward shaping. It gets a frame of digits 0-9, an action set of `up / down / left / right / interact / none`, and a score that ticks when its hypothesis hits. That is it.

This is a local practice rig for the ARC-AGI-3 interactive benchmark. When the real ARC API becomes available, swap the transport layer and your agent's reasoning code keeps running unchanged. Until then, the four built-in puzzles give it a curriculum.

## Built-in puzzles

| Puzzle | Mechanic | Inference skill it trains |
|---|---|---|
| `color_goal` | Reach the cell of the hidden-goal color. Only the score reveals which color was right. | Spatial goal-seeking |
| `pattern_match` | A 3x3 target is shown for 3 turns then hidden. Recreate it in the response region by stepping onto cells and toggling. | Memory under occlusion |
| `sequence_press` | Four colored buttons, a hidden 3-step sequence. Right next press flashes; wrong presses reset progress. | Sequence learning |
| `block_push` | Sokoban-style. Push every block onto its matching target square. | Multi-step planning |

The grid encoding is ARC-native (numeric color codes 0 through 9, agent token as color 2) so an agent that learns the shape here will recognize it when the real benchmark lands.

## Install

```bash
pip install -e .
```

Pure stdlib. No torch, no numpy, no network. Imports in milliseconds.

## Quick start

```python
from arc_sandbox import get_arc_client, Action
from arc_sandbox.frame_encoder import encode_observation

client = get_arc_client()

# Start a puzzle. seed is optional; pass an int for reproducible runs.
session, obs = client.start_puzzle(puzzle="color_goal", seed=42)
print(encode_observation(obs))

# Take actions until you win, lose, or quit.
while not session.is_terminal():
    obs = client.step(Action.RIGHT)
    print(f"turn={obs.turn} score={obs.score} delta={obs.score_delta:+d} status={obs.status.value}")
    if obs.status.value in ("won", "lost"):
        break

# Or end the session cleanly.
final = client.quit_session()
print(f"final: {final.status.value} score={final.score} turns={final.turn}")
```

See `examples/play_color_goal.py` for a complete scripted walkthrough.

## What's in the box

```
arc_sandbox/
  __init__.py             public exports
  arc_client.py           Transport facade. Today routes to local_sim.
  game_state.py           Action, Observation, Session, SessionStatus dataclasses
  frame_encoder.py        Compact text encoder for the grid
  local_sim/
    engine.py             Turn loop, scoring, win detection, session lifecycle
    puzzle_library.py     Puzzle registry + random selection
    puzzles/
      color_goal.py
      pattern_match.py
      sequence_press.py
      block_push.py
```

## Design properties

- **Pure stdlib.** No torch, no numpy, no network. Imports in milliseconds.
- **Seed-reproducible.** Same seed plus same action sequence equals the same outcome, so regression replays just work.
- **Decoupled.** Engine and puzzles communicate only through the dataclass contracts in `game_state.py`. Adding a new puzzle is one file in `puzzles/` plus one line in `puzzle_library.py`.
- **Agent-agnostic.** The simulator does not care whether your agent is an LLM, a transformer policy, or a human at a REPL.
- **Transport-swappable.** When the real ARC-AGI-3 API is published, only `arc_client.py` needs to change. Dataclass contracts and agent code stay the same.

## Adding a new puzzle

1. Create `arc_sandbox/local_sim/puzzles/my_puzzle.py` with a class that implements:
   ```python
   class MyPuzzle:
       name = "my_puzzle"
       def reset(self, seed: int) -> Observation: ...
       def step(self, action: Action) -> Observation: ...
       def win_condition_description(self) -> str: ...
   ```
2. Import and register it in `arc_sandbox/local_sim/puzzle_library.py`:
   ```python
   from arc_sandbox.local_sim.puzzles.my_puzzle import MyPuzzle
   PUZZLES["my_puzzle"] = MyPuzzle
   ```
3. Done. `get_arc_client().start_puzzle(puzzle="my_puzzle")` now works.

Each puzzle is responsible for its own grid rendering, score logic, and win condition. The engine handles session lifecycle, turn counting, and terminal-status stamping.

## Status

Reference implementation of the local-sim path. The real ARC-AGI-3 transport is a TODO and will land here once the API spec is published. Until then, contributions are very welcome:

- Additional puzzles with novel hidden mechanics
- Reference agent implementations (random baseline, scripted, LLM-driven)
- Replay analyzers and visualization tooling
- Test harnesses for new puzzle classes

## License

MIT. See [LICENSE](LICENSE).

## Acknowledgments

Inspired by François Chollet's [ARC Prize](https://arcprize.org) and the move from static benchmarks to interactive ones in ARC-AGI-3. The four puzzles here are original designs that follow the ARC philosophy of hidden mechanics, sparse feedback, and inference-from-play.
