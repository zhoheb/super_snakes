# obstacle.py
from spawning import find_empty_position


class Obstacle:
    def __init__(self, snake_body, food_pos, existing_obstacles=None, powerup_pos=None,
                 wall_positions=None, allowed_positions=None):
        occupied = set(snake_body) | set(wall_positions or [])
        occupied.add(food_pos)
        if powerup_pos:
            occupied.add(powerup_pos)
        occupied.update(obs.position for obs in (existing_obstacles or []))
        self.position = find_empty_position(occupied, allowed_positions)
