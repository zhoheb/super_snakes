"""A minimal clickable UI button: hit-testing plus hover state.

Drawing is left to GameRenderer, matching the rest of the codebase where
entities (Snake, Food, ...) hold state/logic and the renderer owns visuals.
"""
import pygame


class Button:
    def __init__(self, rect, label):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.is_hovered = False

    def refresh_hover(self, mouse_pos):
        self.is_hovered = self.rect.collidepoint(mouse_pos)

    def is_clicked(self, mouse_pos):
        return self.rect.collidepoint(mouse_pos)
