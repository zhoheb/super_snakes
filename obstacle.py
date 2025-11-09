# obstacle.py
import random
from config import CELL_SIZE, WIDTH, HEIGHT, GRID_WIDTH, GRID_HEIGHT


class Obstacle:
    def __init__(self, snake_body, food_pos, existing_obstacles=None, powerup_pos=None, wall_positions=None):
        self.position = self.spawn(snake_body, food_pos, existing_obstacles or [], powerup_pos, wall_positions or [])

    def spawn(self, snake_body, food_pos, existing_obstacles, powerup_pos, wall_positions):
        """Spawn an obstacle at a random position that doesn't overlap with snake, food, power-ups, walls, or other obstacles"""
        attempts = 0
        max_attempts = 100
        
        while attempts < max_attempts:
            x = random.randint(0, GRID_WIDTH - 1) * CELL_SIZE
            y = random.randint(0, GRID_HEIGHT - 1) * CELL_SIZE
            pos = (x, y)
            
            # Check if position is valid (not on snake, food, power-up, walls, or existing obstacles)
            if (pos not in snake_body and 
                pos != food_pos and 
                pos != powerup_pos and
                pos not in wall_positions and
                pos not in [obs.position for obs in existing_obstacles]):
                return pos
            
            attempts += 1
        
        # Fallback: return a position anyway (shouldn't happen often)
        return (random.randint(0, GRID_WIDTH - 1) * CELL_SIZE, 
                random.randint(0, GRID_HEIGHT - 1) * CELL_SIZE)

