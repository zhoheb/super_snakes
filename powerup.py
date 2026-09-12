# powerup.py
import random
from spawning import find_empty_position


class PowerUp:
    def __init__(self, snake_body, food_pos, wall_positions=None, allowed_positions=None):
        occupied = set(snake_body) | set(wall_positions or [])
        occupied.add(food_pos)
        self.position = find_empty_position(occupied, allowed_positions)
        self.type = random.choice(["speed"])  # Expand later with more types
