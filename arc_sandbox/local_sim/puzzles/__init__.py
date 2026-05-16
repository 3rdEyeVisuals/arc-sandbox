"""
puzzles - One module per puzzle, each with a hidden mechanic.

Color code convention used across puzzles (ARC-AGI palette compatible):
    0  background (empty cell)
    1  wall / impassable
    2  agent token
    3  goal / positive target
    4  block (movable)
    5  block target square
    6  button A
    7  button B
    8  button C
    9  button D / pattern flash

Each puzzle is free to repurpose codes for its own mechanic; the agent
sees only the numeric grid and has to infer meaning.
"""
