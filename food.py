# food.py
import random
from config import CELL_SIZE, WIDTH, HEIGHT, GRID_WIDTH, GRID_HEIGHT


class Food:
    def __init__(self, snake_body, wall_positions=None):
        self.position = self.spawn(snake_body, wall_positions or [])

    def spawn(self, snake_body, wall_positions):
        """Spawn food at a position that doesn't overlap with snake or walls"""
        attempts = 0
        max_attempts = 200
        
        while attempts < max_attempts:
            x = random.randint(0, GRID_WIDTH - 1) * CELL_SIZE
            y = random.randint(0, GRID_HEIGHT - 1) * CELL_SIZE
            pos = (x, y)
            
            # Check if position is valid (not on snake or walls)
            if pos not in snake_body and pos not in wall_positions:
                return pos
            
            attempts += 1
        
        # Fallback: return a position anyway (shouldn't happen often)
        return (random.randint(0, GRID_WIDTH - 1) * CELL_SIZE, 
                random.randint(0, GRID_HEIGHT - 1) * CELL_SIZE)
