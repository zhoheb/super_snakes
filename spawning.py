"""Shared random-position spawning used by food, power-ups, and obstacles."""
import random
from constants import CELL_SIZE, GRID_WIDTH, GRID_HEIGHT, MAX_SPAWN_ATTEMPTS


def compute_reachable_positions(start_pos, blocked_positions):
    """Flood-fill (BFS) from start_pos over the grid, treating
    blocked_positions (e.g. a level's hand-designed wall tiles) as
    impassable. Returns the set of every cell actually reachable from
    start_pos, including start_pos itself.

    Levels-mode walls are fixed for the whole round (see
    GameState.reset_game), so this only needs to run once per round - not
    per frame or per spawn - and the result is reused for every food/
    obstacle/power-up placement during that round.
    """
    if start_pos in blocked_positions:
        return set()

    visited = {start_pos}
    queue = [start_pos]
    while queue:
        x, y = queue.pop()
        for neighbor in ((x + CELL_SIZE, y), (x - CELL_SIZE, y), (x, y + CELL_SIZE), (x, y - CELL_SIZE)):
            nx, ny = neighbor
            in_bounds = 0 <= nx < GRID_WIDTH * CELL_SIZE and 0 <= ny < GRID_HEIGHT * CELL_SIZE
            if in_bounds and neighbor not in visited and neighbor not in blocked_positions:
                visited.add(neighbor)
                queue.append(neighbor)

    return visited


def find_empty_position(occupied_positions, allowed_positions=None):
    """Return a random grid cell (in pixel coords) not in occupied_positions.

    If allowed_positions is given (the set of cells actually reachable from
    the snake - see compute_reachable_positions), only cells within it are
    considered, so spawns can never land in a pocket sealed off by walls.
    Otherwise falls back to unchecked random sampling across the whole grid
    (used by Free Play, whose walls are small and randomly generated).
    """
    if allowed_positions is not None:
        candidates = list(allowed_positions - occupied_positions)
        if candidates:
            return random.choice(candidates)
    else:
        for _ in range(MAX_SPAWN_ATTEMPTS):
            pos = (random.randint(0, GRID_WIDTH - 1) * CELL_SIZE,
                   random.randint(0, GRID_HEIGHT - 1) * CELL_SIZE)
            if pos not in occupied_positions:
                return pos

    return (random.randint(0, GRID_WIDTH - 1) * CELL_SIZE,
            random.randint(0, GRID_HEIGHT - 1) * CELL_SIZE)
