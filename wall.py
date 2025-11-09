# wall.py
import random
from config import CELL_SIZE, GRID_WIDTH, GRID_HEIGHT


class Wall:
    def __init__(self, positions):
        """A wall is a collection of connected positions"""
        self.positions = positions  # List of (x, y) tuples


def generate_random_walls(snake_body, food_pos, powerup_pos, obstacles, num_walls=3):
    """
    Generate random wall patterns on the map.
    Creates connected walls that spawn side by side.
    """
    walls = []
    occupied_positions = set(snake_body)
    if food_pos:
        occupied_positions.add(food_pos)
    if powerup_pos:
        occupied_positions.add(powerup_pos)
    occupied_positions.update([obs.position for obs in obstacles])
    
    # Get all wall positions for a single connected structure
    all_wall_positions = []
    
    attempts = 0
    max_attempts = 100
    
    # Try to create a connected wall structure
    while attempts < max_attempts and len(all_wall_positions) < 15:  # Max 15 cells
        # Choose a starting position
        start_x = random.randint(1, GRID_WIDTH - 2)
        start_y = random.randint(1, GRID_HEIGHT - 2)
        start_pos = (start_x * CELL_SIZE, start_y * CELL_SIZE)
        
        # Skip if starting position is occupied
        if start_pos in occupied_positions:
            attempts += 1
            continue
        
        # Add a buffer zone around snake start
        snake_start = snake_body[0] if snake_body else None
        if snake_start:
            buffer_distance = CELL_SIZE * 2
            if (abs(start_pos[0] - snake_start[0]) < buffer_distance and 
                abs(start_pos[1] - snake_start[1]) < buffer_distance):
                attempts += 1
                continue
        
        # Build a connected wall structure
        current_wall_positions = [start_pos]
        visited = {start_pos}
        queue = [start_pos]
        
        # Try to expand from the starting position
        while len(queue) > 0 and len(current_wall_positions) < 15:
            current = queue.pop(0)
            x, y = current
            
            # Get adjacent positions (up, down, left, right)
            neighbors = [
                (x + CELL_SIZE, y),  # Right
                (x - CELL_SIZE, y),  # Left
                (x, y + CELL_SIZE),  # Down
                (x, y - CELL_SIZE),  # Up
            ]
            
            # Randomly decide if we should add neighbors
            for neighbor in neighbors:
                nx, ny = neighbor
                # Check bounds
                if (0 <= nx < GRID_WIDTH * CELL_SIZE and 
                    0 <= ny < GRID_HEIGHT * CELL_SIZE and
                    neighbor not in visited and
                    neighbor not in occupied_positions):
                    
                    # Random chance to add this neighbor (creates branching patterns)
                    if random.random() < 0.4:  # 40% chance to add each neighbor
                        current_wall_positions.append(neighbor)
                        visited.add(neighbor)
                        queue.append(neighbor)
        
        # If we got a good wall structure, use it
        if len(current_wall_positions) >= 3:  # At least 3 cells
            all_wall_positions = current_wall_positions
            break
        
        attempts += 1
    
    # If we found a wall structure, create a single wall object
    if len(all_wall_positions) >= 3:
        walls.append(Wall(all_wall_positions))
    
    return walls

