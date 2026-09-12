# wall.py
import random
from constants import (
    CELL_SIZE, GRID_WIDTH, GRID_HEIGHT,
    MAX_WALL_CELLS, MIN_WALL_CELLS, MAX_WALL_GEN_ATTEMPTS,
    WALL_BRANCH_CHANCE, WALL_SNAKE_BUFFER_CELLS,
)


class Wall:
    def __init__(self, positions):
        """A wall is a collection of connected positions"""
        self.positions = positions  # List of (x, y) tuples


def _build_connected_wall(start_pos, occupied_positions):
    """Breadth-first expand from start_pos into a random connected blob of cells."""
    wall_positions = [start_pos]
    visited = {start_pos}
    queue = [start_pos]

    while queue and len(wall_positions) < MAX_WALL_CELLS:
        x, y = queue.pop(0)
        neighbors = [
            (x + CELL_SIZE, y),
            (x - CELL_SIZE, y),
            (x, y + CELL_SIZE),
            (x, y - CELL_SIZE),
        ]

        for neighbor in neighbors:
            nx, ny = neighbor
            in_bounds = 0 <= nx < GRID_WIDTH * CELL_SIZE and 0 <= ny < GRID_HEIGHT * CELL_SIZE
            if (in_bounds and neighbor not in visited and neighbor not in occupied_positions
                    and random.random() < WALL_BRANCH_CHANCE):
                wall_positions.append(neighbor)
                visited.add(neighbor)
                queue.append(neighbor)

    return wall_positions


def generate_random_walls(snake_body, food_pos, powerup_pos, obstacles, num_walls=3):
    """
    Generate random wall patterns on the map.
    Creates connected walls that spawn side by side.
    """
    occupied_positions = set(snake_body)
    if food_pos:
        occupied_positions.add(food_pos)
    if powerup_pos:
        occupied_positions.add(powerup_pos)
    occupied_positions.update(obs.position for obs in obstacles)

    snake_start = snake_body[0] if snake_body else None
    buffer_distance = CELL_SIZE * WALL_SNAKE_BUFFER_CELLS

    all_wall_positions = []
    attempts = 0

    while attempts < MAX_WALL_GEN_ATTEMPTS and len(all_wall_positions) < MAX_WALL_CELLS:
        start_x = random.randint(1, GRID_WIDTH - 2)
        start_y = random.randint(1, GRID_HEIGHT - 2)
        start_pos = (start_x * CELL_SIZE, start_y * CELL_SIZE)

        if start_pos in occupied_positions:
            attempts += 1
            continue

        if (snake_start and abs(start_pos[0] - snake_start[0]) < buffer_distance
                and abs(start_pos[1] - snake_start[1]) < buffer_distance):
            attempts += 1
            continue

        candidate = _build_connected_wall(start_pos, occupied_positions)
        if len(candidate) >= MIN_WALL_CELLS:
            all_wall_positions = candidate
            break

        attempts += 1

    if len(all_wall_positions) >= MIN_WALL_CELLS:
        return [Wall(all_wall_positions)]
    return []
