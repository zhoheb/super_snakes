"""Level/World definitions and Levels-mode progress persistence.

LEVEL LAYOUT EXTENSION POINT: each Level's `wall_cells` is plain data - a
list of (col, row) grid coordinates - not drawing code. `Level.build_walls()`
converts that data into pixel-space Wall objects once per round (see
GameState.reset_game), reusing the same flat-rounded wall art already used
by Free Play's random walls. To add a level, add another wall_cells list -
then add it to LEVEL_VALIDATIONS (see below) so it gets checked at import
time like every other level.

OBJECTIVE EXTENSION POINT: each Level has an `objective_type` (a string key
into OBJECTIVE_HANDLERS) and `objective_params` (a plain dict of whatever
values that type needs). To add a new objective type: write a
`check_complete(level, game_state)`, optionally a `check_failed(level,
game_state)` (default: never fails), and a `text(level, game_state)`
function, then register them under a new key in OBJECTIVE_HANDLERS. No
other file needs to change - GameState and GameRenderer both go through
Level.check_complete/check_failed/objective_text, never the handler dict
directly.

WORLD EXTENSION POINT: to add a new world, append a World(...) to WORLDS
with its own WORLD_THEMES entry and its own list of 10 Level objects. See
the TODO above WORLD_2_LEVELS/WORLD_3_LEVELS - they currently reuse World
1's layouts as placeholders and need real hand-designed formations later.

SOLVABILITY VALIDATION: every level's wall_cells is checked once at import
time (see _validate_all_levels at the bottom of this file), never per frame.
A level fails validation, and the game refuses to start, if:
  - a wall overlaps the snake's starting cells;
  - any open cell is squeezed through a passage only 1 tile wide - i.e. not
    part of any fully-open 2x2 block, so there's no room to turn or pass
    side by side (see _find_narrow_passages);
  - flood-filling from the snake's start over the non-wall cells (reusing
    spawning.compute_reachable_positions - the same reachability check used
    at runtime to keep food/obstacles/power-ups off unreachable cells)
    leaves any open cell unreachable; or
  - for "reach_goal" levels, the goal cell is itself a wall or unreachable.
This catches layout mistakes at author time, not during play.
"""
import json
import os
from wall import Wall
from constants import CELL_SIZE, GRID_WIDTH, GRID_HEIGHT
from spawning import compute_reachable_positions

TOTAL_LEVELS = 10
SAVE_PATH = os.path.join(os.path.dirname(__file__), "save_data.json")

# Snake always starts occupying these grid cells (see snake.Snake), facing
# right. Layout authoring and validation both anchor to this.
SNAKE_START_CELLS = {(3, 5), (4, 5), (5, 5)}
SNAKE_START_HEAD_CELL = (5, 5)


# ---------------------------------------------------------------------------
# Objective types - data-driven: a Level just names a type + params, and
# GameState/GameRenderer call through Level.check_complete/check_failed/
# objective_text, which dispatch into this table.
# ---------------------------------------------------------------------------

def _check_eat_apples(level, game_state):
    return game_state.score >= level.objective_params["apples"]


def _text_eat_apples(level, game_state):
    target = level.objective_params["apples"]
    progress = min(game_state.score, target) if game_state else 0
    return f"Eat apples: {progress}/{target}"


def _check_survive_time(level, game_state):
    return game_state.level_elapsed_ms >= level.objective_params["seconds"] * 1000


def _text_survive_time(level, game_state):
    target = level.objective_params["seconds"]
    elapsed = int((game_state.level_elapsed_ms if game_state else 0) / 1000)
    return f"Survive: {min(elapsed, target)}s/{target}s"


def _check_reach_length(level, game_state):
    return len(game_state.snake.body) >= level.objective_params["length"]


def _text_reach_length(level, game_state):
    target = level.objective_params["length"]
    current = len(game_state.snake.body) if game_state else 0
    return f"Length: {min(current, target)}/{target}"


def _check_eat_apples_timed(level, game_state):
    return game_state.score >= level.objective_params["apples"]


def _failed_eat_apples_timed(level, game_state):
    limit_ms = level.objective_params["time_limit_seconds"] * 1000
    return (game_state.level_elapsed_ms >= limit_ms
            and game_state.score < level.objective_params["apples"])


def _text_eat_apples_timed(level, game_state):
    apples_target = level.objective_params["apples"]
    limit = level.objective_params["time_limit_seconds"]
    elapsed = int((game_state.level_elapsed_ms if game_state else 0) / 1000)
    remaining = max(0, limit - elapsed)
    progress = min(game_state.score, apples_target) if game_state else 0
    return f"Eat {progress}/{apples_target} apples - {remaining}s left"


def _check_reach_goal(level, game_state):
    return game_state.snake.body[0] == level.goal_pixel_position()


def _text_reach_goal(level, game_state):
    return "Reach the goal tile!"


def _never_fails(level, game_state):
    return False


OBJECTIVE_HANDLERS = {
    "eat_apples": {
        "check_complete": _check_eat_apples, "check_failed": _never_fails, "text": _text_eat_apples,
    },
    "survive_time": {
        "check_complete": _check_survive_time, "check_failed": _never_fails, "text": _text_survive_time,
    },
    "reach_length": {
        "check_complete": _check_reach_length, "check_failed": _never_fails, "text": _text_reach_length,
    },
    "eat_apples_timed": {
        "check_complete": _check_eat_apples_timed, "check_failed": _failed_eat_apples_timed,
        "text": _text_eat_apples_timed,
    },
    "reach_goal": {
        "check_complete": _check_reach_goal, "check_failed": _never_fails, "text": _text_reach_goal,
    },
}


class Level:
    def __init__(self, number, wall_cells=None, name=None,
                 objective_type="eat_apples", objective_params=None, goal_cell=None):
        self.number = number
        self.name = name or f"Level {number}"
        self.wall_cells = wall_cells or []      # [(col, row), ...] hand-designed stone formation
        self.objective_type = objective_type
        self.objective_params = objective_params or {"apples": 10}
        self.goal_cell = goal_cell              # (col, row); only used by "reach_goal" objectives

    def build_walls(self):
        """Convert this level's hand-placed grid cells into pixel-space Wall
        objects. Called once when the level loads (GameState.reset_game),
        not per-frame - the layout is fixed for the whole round."""
        positions = [(col * CELL_SIZE, row * CELL_SIZE) for col, row in self.wall_cells]
        return [Wall(positions)] if positions else []

    def goal_pixel_position(self):
        if self.goal_cell is None:
            return None
        col, row = self.goal_cell
        return (col * CELL_SIZE, row * CELL_SIZE)

    def check_complete(self, game_state):
        """Return True once this level's objective has been met."""
        return OBJECTIVE_HANDLERS[self.objective_type]["check_complete"](self, game_state)

    def check_failed(self, game_state):
        """Return True if the objective can no longer be met (e.g. a timed
        objective's clock ran out). Default: never fails outside the normal
        collision/off-screen loss path - see _never_fails."""
        return OBJECTIVE_HANDLERS[self.objective_type]["check_failed"](self, game_state)

    def objective_text(self, game_state=None):
        """Human-readable objective + live progress, shown in the in-game
        HUD. game_state is optional so this can also be called for display
        purposes (e.g. a future level-select preview) without a live round."""
        return OBJECTIVE_HANDLERS[self.objective_type]["text"](self, game_state)


class World:
    def __init__(self, number, name, theme, levels):
        self.number = number
        self.name = name
        self.theme = theme  # dict of background colors, see WORLD_THEMES
        self.levels = levels  # list of 10 Level objects

    def get_level(self, level_number):
        return self.levels[level_number - 1]


def _level(number, wall_cells, objective_type="eat_apples", objective_params=None, goal_cell=None):
    return Level(number, wall_cells=wall_cells, objective_type=objective_type,
                 objective_params=objective_params, goal_cell=goal_cell)


# ---------------------------------------------------------------------------
# World 1 level layouts. Coordinates are (col, row) grid cells (grid is 20
# wide x 15 tall); Level.build_walls() converts these to pixel positions.
#
# Each level is a recognizable rock formation (not a dense maze grid) with a
# minimum path width of 2-3 tiles everywhere - no forced 1-wide corridors.
# Difficulty ramps via formation complexity, how much open space is left, and
# the level's objective/time pressure, not via cramped passages. Every layout
# was authored, then run through two automated finishing checks before being
# hand-verified here as static data: (1) a reachability flood-fill from the
# snake's start (same one _validate_all_levels/compute_reachable_positions
# runs below) confirming every open cell is reachable, and (2) a "no 1-wide
# passage" check confirming every open cell belongs to at least one fully-
# open 2x2 block (i.e. there's always room to turn or pass side by side, not
# just follow a single forced line).
# ---------------------------------------------------------------------------
WORLD_1_LEVELS = [
    # "Four Corners" - four small 2x2 rock clusters tucked into the corners.
    # Pure introduction: almost the whole board is open field.
    _level(1, [
        (2, 2), (2, 11), (2, 12), (3, 2), (3, 11), (3, 12),
        (16, 2), (16, 3), (16, 11), (16, 12), (17, 2), (17, 3), (17, 11), (17, 12),
    ], objective_type="eat_apples", objective_params={"apples": 6}),

    # "The Gate" - one wall across the middle third of the board, with two
    # clear 3-wide gaps offering a choice of route through.
    _level(2, [
        (5, 8), (6, 8), (10, 6), (10, 7), (10, 8), (11, 6), (11, 7), (11, 8), (15, 6), (15, 7), (15, 8),
    ], objective_type="eat_apples", objective_params={"apples": 8}),

    # "The Crossroads" - a plus/cross centered on the board, arms a few tiles
    # thick, all four quadrants around it left fully open.
    _level(3, [
        (3, 8), (3, 9), (4, 8), (4, 9), (5, 8), (5, 9), (6, 8), (6, 9), (7, 7), (7, 8), (7, 9),
        (8, 2), (8, 3), (8, 4), (8, 5), (8, 6), (8, 7), (8, 8), (8, 9), (8, 10), (8, 11), (8, 12),
        (9, 2), (9, 3), (9, 4), (9, 5), (9, 6), (9, 7), (9, 8), (9, 9), (9, 10), (9, 11), (9, 12),
        (10, 2), (10, 3), (10, 4), (10, 5), (10, 6), (10, 7), (10, 8), (10, 9), (10, 10), (10, 11), (10, 12),
        (11, 7), (11, 8), (11, 9), (12, 7), (12, 8), (12, 9), (13, 7), (13, 8), (13, 9),
        (14, 7), (14, 8), (14, 9), (15, 7), (15, 8), (15, 9), (16, 7), (16, 8), (16, 9),
    ], objective_type="reach_length", objective_params={"length": 12}),

    # "The X" - two stepped/blocky diagonal lines crossing near center, with
    # a wide clear gap at the intersection and open space in all 4 corners.
    _level(4, [
        (2, 0), (2, 1), (2, 2), (2, 12), (2, 13), (2, 14), (3, 0), (3, 1), (3, 2), (3, 12), (3, 13), (3, 14),
        (4, 0), (4, 1), (4, 2), (4, 10), (4, 11), (4, 12), (4, 13), (4, 14), (5, 2), (5, 10), (5, 11), (5, 12),
        (6, 2), (6, 10), (6, 11), (6, 12), (12, 2), (12, 3), (12, 4), (12, 10), (12, 11), (12, 12),
        (13, 2), (13, 3), (13, 4), (13, 10), (13, 11), (13, 12), (14, 0), (14, 1), (14, 2), (14, 3), (14, 4),
        (14, 10), (14, 11), (14, 12), (14, 13), (14, 14), (15, 0), (15, 1), (15, 2), (15, 12), (15, 13), (15, 14),
        (16, 0), (16, 1), (16, 2), (16, 12), (16, 13), (16, 14), (17, 0), (17, 14),
    ], objective_type="eat_apples", objective_params={"apples": 10}),

    # "The Spiral" - a single spiral arm curling inward from one side, left
    # open at its inner end so the center is never a trap.
    _level(5, [
        (5, 2), (5, 8), (5, 9), (5, 10), (5, 11), (5, 12), (6, 2), (6, 8), (6, 9), (6, 10), (6, 11), (6, 12),
        (7, 2), (7, 3), (7, 4), (7, 5), (7, 6), (7, 7), (7, 8), (7, 9), (7, 10), (7, 11), (7, 12),
        (8, 2), (8, 3), (8, 4), (8, 10), (8, 11), (8, 12), (9, 2), (9, 3), (9, 4), (9, 10), (9, 11), (9, 12),
        (10, 2), (10, 3), (10, 4), (10, 10), (10, 11), (10, 12), (11, 2), (11, 3), (11, 4), (11, 10), (11, 11), (11, 12),
        (12, 2), (12, 3), (12, 4), (12, 10), (12, 11), (12, 12), (13, 2), (13, 3), (13, 4), (13, 10), (13, 11), (13, 12),
        (14, 2), (14, 3), (14, 4), (14, 7), (14, 8), (14, 9), (14, 10), (14, 11), (14, 12),
        (15, 2), (15, 3), (15, 4), (15, 7), (15, 8), (15, 9), (15, 10), (15, 11), (15, 12),
        (16, 2), (16, 3), (16, 4), (16, 7), (16, 8), (16, 9), (16, 10), (16, 11), (16, 12),
    ], objective_type="survive_time", objective_params={"seconds": 25}),

    # "The Pinwheel" - four L-shaped clusters, one per quadrant, each rotated
    # 90 degrees from the next so together they suggest spinning blades.
    # Center stays completely open.
    _level(6, [
        (2, 2), (2, 8), (2, 9), (2, 10), (2, 11), (2, 12), (3, 2), (3, 8), (3, 9), (3, 10), (3, 11), (3, 12),
        (4, 2), (4, 11), (4, 12), (5, 2), (5, 11), (5, 12), (6, 2), (6, 11), (6, 12), (7, 2), (7, 3), (7, 11), (7, 12),
        (12, 2), (12, 3), (12, 11), (12, 12), (13, 2), (13, 3), (13, 11), (13, 12), (14, 2), (14, 3), (14, 11), (14, 12),
        (15, 2), (15, 3), (15, 11), (15, 12), (16, 2), (16, 3), (16, 4), (16, 5), (16, 9), (16, 10), (16, 11), (16, 12),
        (17, 2), (17, 3), (17, 4), (17, 5), (17, 9), (17, 10), (17, 11), (17, 12),
    ], objective_type="eat_apples_timed", objective_params={"apples": 8, "time_limit_seconds": 30}),

    # "The Serpentine" - a wide S/zigzag wall (2 tiles thick) with generous
    # 3+ tile gaps between segments, gently guiding movement without ever
    # fully blocking a route.
    _level(7, [
        (2, 11), (2, 12), (3, 11), (3, 12), (4, 11), (4, 12), (5, 11), (5, 12), (6, 11), (6, 12),
        (7, 3), (7, 4), (7, 11), (7, 12), (8, 3), (8, 4), (8, 7), (8, 8), (8, 11), (8, 12),
        (9, 3), (9, 4), (9, 7), (9, 8), (9, 11), (9, 12), (10, 3), (10, 4), (10, 7), (10, 8), (10, 11), (10, 12),
        (11, 3), (11, 4), (11, 7), (11, 8), (11, 11), (11, 12), (12, 7), (12, 8), (13, 7), (13, 8),
        (14, 7), (14, 8), (15, 7), (15, 8), (16, 7), (16, 8), (17, 7), (17, 8),
    ], objective_type="reach_goal", goal_cell=(19, 14)),

    # "The Ring" - an octagonal ring of rocks with one clear 3-wide opening;
    # both the inside and outside of the ring stay open and connected
    # through the gap.
    _level(8, [
        (8, 4), (8, 10), (9, 3), (9, 4), (9, 10), (9, 11), (10, 2), (10, 3), (10, 11), (10, 12),
        (11, 2), (11, 3), (11, 11), (11, 12), (12, 2), (12, 3), (12, 11), (12, 12), (13, 2), (13, 3), (13, 11), (13, 12),
        (14, 3), (14, 4), (14, 10), (14, 11), (15, 4), (15, 5), (15, 6), (15, 7), (15, 8), (15, 9), (15, 10),
        (16, 5), (16, 6), (16, 7), (16, 8), (16, 9),
    ], objective_type="survive_time", objective_params={"seconds": 35}),

    # "Nested Diamonds" - a large diamond outline with a gap on one side, and
    # a smaller diamond inside it with an offset gap so the two openings
    # don't line up. Passages inside/between both stay 2-3 tiles wide.
    _level(9, [
        (7, 7), (8, 6), (8, 7), (8, 8), (9, 5), (9, 6), (9, 7), (9, 8), (9, 9),
        (10, 4), (10, 5), (10, 6), (10, 7), (11, 3), (11, 4), (11, 5), (12, 2), (12, 3), (12, 4), (12, 8), (12, 9),
        (13, 3), (13, 4), (13, 8), (14, 4), (14, 5), (14, 6), (14, 7), (14, 8),
        (15, 5), (15, 6), (15, 7), (15, 8), (15, 9), (16, 6), (16, 7), (16, 8), (17, 7),
    ], objective_type="eat_apples_timed", objective_params={"apples": 10, "time_limit_seconds": 35}),

    # "The Fortress" - a partial outer ring (bigger than The Ring, with two
    # gaps) combined with a smaller plus/cross in the very center. The
    # hardest level in the world, but still generous 2-3 tile passages
    # throughout - the challenge is the combination of shapes, not tightness.
    _level(10, [
        (7, 3), (7, 4), (7, 10), (7, 11), (8, 2), (8, 3), (8, 4), (8, 10), (8, 11), (8, 12),
        (9, 2), (9, 3), (9, 6), (9, 7), (9, 8), (9, 12), (10, 2), (10, 6), (10, 7), (10, 8), (10, 12),
        (11, 2), (11, 5), (11, 6), (11, 7), (11, 8), (11, 9), (11, 12), (12, 2), (12, 5), (12, 6), (12, 7), (12, 8), (12, 9), (12, 12),
        (13, 2), (13, 5), (13, 6), (13, 7), (13, 8), (13, 9), (13, 12), (14, 2), (14, 6), (14, 7), (14, 8), (14, 12),
        (15, 2), (15, 6), (15, 7), (15, 8), (15, 12), (16, 2), (16, 3), (16, 4), (16, 10), (16, 11), (16, 12),
        (17, 3), (17, 4), (17, 10), (17, 11),
    ], objective_type="reach_goal", goal_cell=(19, 12)),
]

# TODO(worlds-2-3-content): World 2 and World 3 currently reuse World 1's
# exact 10 level layouts/objectives as placeholders - only the color theme
# differs for now. Before shipping these worlds, design real, unique
# wall_cells formations (and consider varying objective assignments) for
# each, following the same escalating difficulty pattern used above, and
# point WORLD_2_LEVELS / WORLD_3_LEVELS at their own lists instead of
# WORLD_1_LEVELS.
WORLD_2_LEVELS = WORLD_1_LEVELS
WORLD_3_LEVELS = WORLD_1_LEVELS

# Per-world color theme. Reused for both that world's level-select screen
# background and its in-game background (see GameRenderer). World 1's colors
# match the game's original grass-green palette exactly, so Free Play (which
# always uses the plain, non-themed background) is visually unaffected.
WORLD_THEMES = {
    1: {
        "game_bg_top": (68, 124, 74), "game_bg_bottom": (54, 106, 62),
        "menu_bg_top": (104, 176, 94), "menu_bg_bottom": (72, 138, 66),
    },
    2: {
        "game_bg_top": (58, 88, 128), "game_bg_bottom": (40, 64, 100),
        "menu_bg_top": (88, 122, 168), "menu_bg_bottom": (54, 80, 126),
    },
    3: {
        "game_bg_top": (118, 70, 96), "game_bg_bottom": (88, 48, 70),
        "menu_bg_top": (150, 92, 116), "menu_bg_bottom": (108, 60, 86),
    },
}

WORLDS = [
    World(1, "World 1", WORLD_THEMES[1], WORLD_1_LEVELS),
    World(2, "World 2", WORLD_THEMES[2], WORLD_2_LEVELS),
    World(3, "World 3", WORLD_THEMES[3], WORLD_3_LEVELS),
]


def _find_narrow_passages(wall_cells):
    """Return the open (col, row) cells that are squeezed through a passage
    only 1 tile wide - i.e. not part of any fully-open 2x2 block, so there's
    no room to turn or pass side by side. Checked in grid-cell space (not
    pixels) since it's a layout-shape property, independent of CELL_SIZE."""
    all_cells = {(c, r) for c in range(GRID_WIDTH) for r in range(GRID_HEIGHT)}
    open_cells = all_cells - wall_cells
    narrow = []
    for (c, r) in open_cells:
        has_open_2x2 = False
        for dc, dr in ((0, 0), (-1, 0), (0, -1), (-1, -1)):
            block = [(c + dc, r + dr), (c + dc + 1, r + dr), (c + dc, r + dr + 1), (c + dc + 1, r + dr + 1)]
            if all(cell in open_cells for cell in block):
                has_open_2x2 = True
                break
        if not has_open_2x2:
            narrow.append((c, r))
    return narrow


def _validate_level(level):
    """Solvability check, run once at import time (see _validate_all_levels):
    the wall layout must not overlap the snake's start, every open cell
    (plus the goal cell, if any) must be reachable from the start, and no
    open cell may be squeezed through a 1-tile-wide passage - there must
    always be room to turn or pass side by side, not just follow a forced
    single line. Reuses the exact BFS the game uses at runtime for spawn
    placement, so the reachability guarantee is the same one the player
    actually gets, not a separate approximation.
    """
    wall_cells = set(level.wall_cells)
    overlap = wall_cells & SNAKE_START_CELLS
    if overlap:
        raise ValueError(f"Level {level.number}: wall_cells overlap the snake's start cells {overlap}")

    narrow = _find_narrow_passages(wall_cells)
    if narrow:
        raise ValueError(
            f"Level {level.number}: {len(narrow)} cell(s) form a 1-tile-wide passage "
            f"with no room to turn: {narrow[:5]}{'...' if len(narrow) > 5 else ''}"
        )

    wall_positions = {(col * CELL_SIZE, row * CELL_SIZE) for col, row in wall_cells}
    start_head_pos = (SNAKE_START_HEAD_CELL[0] * CELL_SIZE, SNAKE_START_HEAD_CELL[1] * CELL_SIZE)
    reachable = compute_reachable_positions(start_head_pos, wall_positions)

    total_cells = GRID_WIDTH * GRID_HEIGHT
    total_open = total_cells - len(wall_positions)
    if len(reachable) != total_open:
        raise ValueError(
            f"Level {level.number}: {total_open - len(reachable)} open cell(s) are unreachable "
            f"from the snake's start - layout may trap the snake or make food unspawnable."
        )

    if level.goal_cell is not None:
        goal_pos = level.goal_pixel_position()
        if goal_pos in wall_positions:
            raise ValueError(f"Level {level.number}: goal_cell {level.goal_cell} sits on a wall tile.")
        if goal_pos not in reachable:
            raise ValueError(f"Level {level.number}: goal_cell {level.goal_cell} is unreachable from the start.")


def _validate_all_levels():
    for level in WORLD_1_LEVELS:
        _validate_level(level)
    # World 2/3 currently alias WORLD_1_LEVELS (see TODO above), so they're
    # already covered; this loop will also validate their own layouts for
    # free once they get real ones.


_validate_all_levels()


def _default_world_progress(world_number):
    return {
        "unlocked_levels": [1] if world_number == 1 else [],
        "completed_levels": [],
        "level_high_scores": {},
    }


def _default_progress():
    return {
        "unlocked_worlds": [1],
        "worlds": {"1": _default_world_progress(1)},
        "free_play_high_score": 0,
    }


def _migrate_legacy_progress(data):
    """Older saves stored a single flat unlocked/completed/level_high_scores
    set (pre-Worlds). Fold that into World 1's progress so existing players
    don't lose it."""
    if "worlds" in data:
        return data
    migrated = _default_progress()
    migrated["worlds"]["1"] = {
        "unlocked_levels": data.get("unlocked", [1]),
        "completed_levels": data.get("completed", []),
        "level_high_scores": data.get("level_high_scores", {}),
    }
    migrated["free_play_high_score"] = data.get("free_play_high_score", 0)
    return migrated


def load_progress():
    """Load saved Levels-mode progress and high scores, falling back to
    defaults if there's no save file yet or it's unreadable/corrupt."""
    if os.path.exists(SAVE_PATH):
        try:
            with open(SAVE_PATH, "r") as save_file:
                data = json.load(save_file)
            data = _migrate_legacy_progress(data)

            progress = _default_progress()
            progress.update(data)
            progress.setdefault("worlds", {})
            progress.setdefault("unlocked_worlds", [1])
            if 1 not in progress["unlocked_worlds"]:
                progress["unlocked_worlds"].append(1)  # World 1 is always unlocked

            world_1 = progress["worlds"].setdefault("1", _default_world_progress(1))
            if 1 not in world_1["unlocked_levels"]:
                world_1["unlocked_levels"].append(1)  # Level 1 is always unlocked

            return progress
        except (json.JSONDecodeError, OSError, TypeError, KeyError):
            pass
    return _default_progress()


def save_progress(progress):
    try:
        with open(SAVE_PATH, "w") as save_file:
            json.dump(progress, save_file)
    except OSError:
        pass  # Best-effort persistence; a failed save shouldn't crash the game
