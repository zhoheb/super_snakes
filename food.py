# food.py
import pygame
from spawning import find_empty_position


class Food:
    def __init__(self, snake_body, wall_positions=None, allowed_positions=None):
        occupied = set(snake_body) | set(wall_positions or [])
        self.position = find_empty_position(occupied, allowed_positions)
        self.spawn_time = pygame.time.get_ticks()
