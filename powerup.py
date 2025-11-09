# powerup.py
import random
from config import CELL_SIZE, WIDTH, HEIGHT, GRID_WIDTH, GRID_HEIGHT

class PowerUp:
    def __init__(self, snake_body, food_pos, wall_positions=None):
        self.position = self.spawn(snake_body, food_pos, wall_positions or [])
        self.type = random.choice(["speed"])  # Expand later with more types

    def spawn(self, snake_body, food_pos, wall_positions):
        """Spawn power-up at a position that doesn't overlap with snake, food, or walls"""
        attempts = 0
        max_attempts = 200
        
        while attempts < max_attempts:
            x = random.randint(0, GRID_WIDTH - 1) * CELL_SIZE
            y = random.randint(0, GRID_HEIGHT - 1) * CELL_SIZE
            pos = (x, y)
            
            # Check if position is valid (not on snake, food, or walls)
            if pos not in snake_body and pos != food_pos and pos not in wall_positions:
                return pos
            
            attempts += 1
        
        # Fallback: return a position anyway (shouldn't happen often)
        return (random.randint(0, GRID_WIDTH - 1) * CELL_SIZE, 
                random.randint(0, GRID_HEIGHT - 1) * CELL_SIZE)
