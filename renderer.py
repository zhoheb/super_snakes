import pygame
import math
from constants import *
APPLE_RED = (255, 50, 50)
APPLE_DARK_RED = (200, 0, 0)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
CYAN = (0, 255, 255)

class GameRenderer:
    def __init__(self, screen):
        self.screen = screen
        self.font = pygame.font.SysFont("Arial", 16)  # Smaller font
        self.big_font = pygame.font.SysFont("Arial", 32)  # Smaller big font

    def draw_game(self, game_state):
        """Draw the main game screen"""
        # Draw grid pattern first
        self.draw_grid()
        
        # Draw walls (behind everything)
        for wall in game_state.walls:
            self.draw_wall(wall.positions)
        
        # Draw obstacles
        for obstacle in game_state.obstacles:
            self.draw_obstacle(obstacle.position)
        
        # Draw snake
        self.draw_snake(game_state.snake.body, game_state.snake.direction)
        
        # Draw food
        self.draw_food(game_state.food.position)
        
        # Draw power-up
        if game_state.powerup:
            self.draw_powerup(game_state.powerup.position, pygame.time.get_ticks())
            
    def draw_hud(self, game_state):
        """Draw the heads-up display"""
        score_text = self.font.render(f"Score: {game_state.score}", True, WHITE)
        money_text = self.font.render(f"Money: ${game_state.money}", True, GREEN)
        
        self.screen.blit(score_text, (10, 10))
        self.screen.blit(money_text, (10, 30))
        
    def draw_menu(self, game_state):
        """Draw the main menu screen"""
        self.draw_text("SUPER SNAKES", self.big_font, WHITE, -60)
        self.draw_text("Press SPACE to Start", self.font, WHITE)
        self.draw_text(f"High Score: {game_state.high_score}", self.font, CYAN, 40)
        self.draw_text(f"Money: ${game_state.money}", self.font, GREEN, 80)
        self.draw_text("Press S to open Shop", self.font, WHITE, 120)
        
    def draw_shop(self, game_state, shop):
        """Draw the shop interface"""
        # Shop title
        self.draw_text("ITEM SHOP", self.big_font, YELLOW, -200)
        self.draw_text(f"Money: ${game_state.money}", self.font, GREEN, -150)
        
        # Draw each shop item
        y_offset = -80
        for i, (upgrade_type, level) in enumerate(game_state.shop_upgrades.items()):
            y_pos = y_offset + (i * 60)
            cost = shop.get_upgrade_cost(upgrade_type)
            can_afford = shop.can_afford_upgrade(upgrade_type)
            color = WHITE if can_afford else (100, 100, 100)
            
            # Draw item description
            description = shop.get_upgrade_description(upgrade_type)
            self.draw_text(f"{i+1}. {description}", self.font, color, y_pos)
            
            # Draw cost
            cost_color = GREEN if can_afford else RED
            self.draw_text(f"${cost}", self.font, cost_color, y_pos + 20)
        
        # Instructions
        self.draw_text("Press 1-4 to buy, SPACE to start new round", self.font, WHITE, 180)

    def draw_text(self, text, font, color, y_offset=0):
        try:
            surface = font.render(text, True, color)
            rect = surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 + y_offset))
            self.screen.blit(surface, rect)
        except:
            pass  # Fail silently if text rendering fails

    def draw_snake(self, snake_body, direction):
        """Draw snake with cartoony style - aligned exactly with hitbox position"""
        segment_size = CELL_SIZE  # Use full cell size for consistent hitboxes
        
        # Draw body segments - aligned with hitbox (x, y) position
        for i, segment in enumerate(snake_body):
            x, y = segment
            # Draw at exact hitbox position (x, y), not centered
            draw_x = x
            draw_y = y
            center_x = x + segment_size // 2
            center_y = y + segment_size // 2
            
            # Draw shadow for depth
            pygame.draw.rect(self.screen, (20, 20, 20), (draw_x + 2, draw_y + 2, segment_size, segment_size))
            
            # Draw main body segment
            if i == 0:
                # Head - brighter green
                pygame.draw.rect(self.screen, LIGHT_GREEN, (draw_x, draw_y, segment_size, segment_size))
                pygame.draw.rect(self.screen, DARK_GREEN, (draw_x, draw_y, segment_size, segment_size), 2)
                
                # Draw eyes based on direction
                eye_size = 5
                if direction == "RIGHT":
                    pygame.draw.circle(self.screen, WHITE, (center_x + 12, center_y - 8), eye_size)
                    pygame.draw.circle(self.screen, WHITE, (center_x + 12, center_y + 8), eye_size)
                    pygame.draw.circle(self.screen, BLACK, (center_x + 14, center_y - 8), 3)
                    pygame.draw.circle(self.screen, BLACK, (center_x + 14, center_y + 8), 3)
                elif direction == "LEFT":
                    pygame.draw.circle(self.screen, WHITE, (center_x - 12, center_y - 8), eye_size)
                    pygame.draw.circle(self.screen, WHITE, (center_x - 12, center_y + 8), eye_size)
                    pygame.draw.circle(self.screen, BLACK, (center_x - 14, center_y - 8), 3)
                    pygame.draw.circle(self.screen, BLACK, (center_x - 14, center_y + 8), 3)
                elif direction == "UP":
                    pygame.draw.circle(self.screen, WHITE, (center_x - 8, center_y - 12), eye_size)
                    pygame.draw.circle(self.screen, WHITE, (center_x + 8, center_y - 12), eye_size)
                    pygame.draw.circle(self.screen, BLACK, (center_x - 8, center_y - 14), 3)
                    pygame.draw.circle(self.screen, BLACK, (center_x + 8, center_y - 14), 3)
                elif direction == "DOWN":
                    pygame.draw.circle(self.screen, WHITE, (center_x - 8, center_y + 12), eye_size)
                    pygame.draw.circle(self.screen, WHITE, (center_x + 8, center_y + 12), eye_size)
                    pygame.draw.circle(self.screen, BLACK, (center_x - 8, center_y + 14), 3)
                    pygame.draw.circle(self.screen, BLACK, (center_x + 8, center_y + 14), 3)
            else:
                # Body segments - darker green
                pygame.draw.rect(self.screen, GREEN, (draw_x, draw_y, segment_size, segment_size))
                pygame.draw.rect(self.screen, DARK_GREEN, (draw_x, draw_y, segment_size, segment_size), 2)
                # Add highlight
                pygame.draw.rect(self.screen, LIGHT_GREEN, (draw_x + 4, draw_y + 4, segment_size // 3, segment_size // 3))

    def draw_food(self, position):
        """Draw food as a cute apple - aligned exactly with hitbox position"""
        x, y = position
        segment_size = CELL_SIZE  # Use full cell size for consistent hitboxes
        # Draw at exact hitbox position (x, y), not centered
        draw_x = x
        draw_y = y
        center_x = x + segment_size // 2
        center_y = y + segment_size // 2
        
        # Draw shadow
        pygame.draw.rect(self.screen, (20, 20, 20), (draw_x + 2, draw_y + 2, segment_size, segment_size))
        
        # Draw apple body
        pygame.draw.rect(self.screen, APPLE_RED, (draw_x, draw_y, segment_size, segment_size))
        pygame.draw.rect(self.screen, APPLE_DARK_RED, (draw_x, draw_y, segment_size, segment_size), 2)
        
        # Draw highlight
        pygame.draw.circle(self.screen, (255, 150, 150), (center_x - 8, center_y - 8), segment_size // 4)
        
        # Draw leaf/stem at top
        leaf_points = [
            (center_x, draw_y),
            (center_x - 6, draw_y - 4),
            (center_x + 4, draw_y - 2)
        ]
        pygame.draw.polygon(self.screen, (0, 200, 0), leaf_points)
        pygame.draw.line(self.screen, (0, 100, 0), (center_x, draw_y), (center_x, draw_y + 4), 2)

    def draw_powerup(self, position, time):
        """Draw power-up as a sparkly star - aligned exactly with hitbox position"""
        x, y = position
        segment_size = CELL_SIZE  # Use full cell size for consistent hitboxes
        # Draw at exact hitbox position (x, y), not centered
        draw_x = x
        draw_y = y
        center_x = x + segment_size // 2
        center_y = y + segment_size // 2
        radius = segment_size // 2
        
        # Draw shadow
        pygame.draw.rect(self.screen, (20, 20, 20), (draw_x + 2, draw_y + 2, segment_size, segment_size))
        
        # Pulsing effect based on time
        pulse = int(4 * (time % 1000) / 1000)
        
        # Draw glow effect
        for i in range(3):
            glow_radius = radius + pulse + i * 2
            alpha = 50 - i * 15
            glow_surface = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow_surface, (*CYAN, alpha), (glow_radius, glow_radius), glow_radius)
            self.screen.blit(glow_surface, (center_x - glow_radius, center_y - glow_radius))
        
        # Draw star shape
        star_points = []
        outer_radius = radius - 4
        inner_radius = outer_radius // 2
        for i in range(10):
            angle = i * math.pi / 5 - math.pi / 2  # Start from top, rotate properly
            if i % 2 == 0:
                star_points.append((center_x + outer_radius * math.cos(angle), 
                                   center_y + outer_radius * math.sin(angle)))
            else:
                star_points.append((center_x + inner_radius * math.cos(angle),
                                   center_y + inner_radius * math.sin(angle)))
        
        pygame.draw.polygon(self.screen, YELLOW, star_points)
        pygame.draw.polygon(self.screen, ORANGE, star_points, 2)
        
        # Draw center sparkle
        pygame.draw.circle(self.screen, WHITE, (center_x, center_y), 4)

    def draw_obstacle(self, position):
        """Draw obstacle as a spiky rock - aligned exactly with hitbox position"""
        x, y = position
        segment_size = CELL_SIZE  # Use full cell size for consistent hitboxes
        # Draw at exact hitbox position (x, y), not centered
        draw_x = x
        draw_y = y
        center_x = x + segment_size // 2
        center_y = y + segment_size // 2
        
        # Draw shadow
        pygame.draw.rect(self.screen, (20, 20, 20), (draw_x + 2, draw_y + 2, segment_size, segment_size))
        
        # Draw main body (dark gray/red)
        pygame.draw.rect(self.screen, (100, 50, 50), (draw_x, draw_y, segment_size, segment_size))
        pygame.draw.rect(self.screen, (150, 75, 75), (draw_x, draw_y, segment_size, segment_size), 2)
        
        # Draw spikes on corners (small triangles)
        spike_size = 6
        # Top-left spike
        pygame.draw.polygon(self.screen, (80, 40, 40), [(draw_x, draw_y), (draw_x + spike_size, draw_y), (draw_x, draw_y + spike_size)])
        # Top-right spike
        pygame.draw.polygon(self.screen, (80, 40, 40), [(draw_x + segment_size, draw_y), (draw_x + segment_size - spike_size, draw_y), (draw_x + segment_size, draw_y + spike_size)])
        # Bottom-left spike
        pygame.draw.polygon(self.screen, (80, 40, 40), [(draw_x, draw_y + segment_size), (draw_x + spike_size, draw_y + segment_size), (draw_x, draw_y + segment_size - spike_size)])
        # Bottom-right spike
        pygame.draw.polygon(self.screen, (80, 40, 40), [(draw_x + segment_size, draw_y + segment_size), (draw_x + segment_size - spike_size, draw_y + segment_size), (draw_x + segment_size, draw_y + segment_size - spike_size)])
        
        # Draw warning symbol (X)
        line_width = 2
        pygame.draw.line(self.screen, RED, 
                         (draw_x + segment_size // 4, draw_y + segment_size // 4),
                         (draw_x + segment_size * 3 // 4, draw_y + segment_size * 3 // 4), line_width)
        pygame.draw.line(self.screen, RED,
                         (draw_x + segment_size * 3 // 4, draw_y + segment_size // 4),
                         (draw_x + segment_size // 4, draw_y + segment_size * 3 // 4), line_width)

    def draw_wall(self, positions):
        """Draw walls as solid blocks with a brick-like pattern - aligned exactly with hitbox position"""
        for pos in positions:
            x, y = pos
            wall_size = CELL_SIZE
            draw_x = x
            draw_y = y
            
            # Draw shadow
            pygame.draw.rect(self.screen, (10, 10, 10), 
                           (draw_x + 2, draw_y + 2, wall_size, wall_size))
            
            # Draw main wall block (gray with darker outline)
            pygame.draw.rect(self.screen, (80, 80, 90), 
                           (draw_x, draw_y, wall_size, wall_size))
            pygame.draw.rect(self.screen, (50, 50, 60), 
                           (draw_x, draw_y, wall_size, wall_size), 2)
            
            # Draw brick pattern lines
            # Horizontal line in the middle
            pygame.draw.line(self.screen, (60, 60, 70), 
                           (draw_x, draw_y + wall_size // 2), 
                           (draw_x + wall_size, draw_y + wall_size // 2), 1)
            
            # Vertical lines for brick pattern (alternating)
            if (x // CELL_SIZE) % 2 == 0:
                pygame.draw.line(self.screen, (60, 60, 70),
                               (draw_x + wall_size // 2, draw_y),
                               (draw_x + wall_size // 2, draw_y + wall_size // 2), 1)
            else:
                pygame.draw.line(self.screen, (60, 60, 70),
                               (draw_x + wall_size // 2, draw_y + wall_size // 2),
                               (draw_x + wall_size // 2, draw_y + wall_size), 1)
            
            # Add highlight on top-left corner
            pygame.draw.line(self.screen, (100, 100, 110), 
                           (draw_x, draw_y), (draw_x + wall_size // 3, draw_y), 2)
            pygame.draw.line(self.screen, (100, 100, 110),
                           (draw_x, draw_y), (draw_x, draw_y + wall_size // 3), 2)

    def draw_grid(self):
        """Draw visible borders - thickness matches snake block size"""
        border_thickness = max(1, CELL_SIZE // 10)  # Proportional to cell size, but visible
        
        # Draw all vertical lines
        for x in range(GRID_WIDTH + 1):
            cell_x = x * CELL_SIZE
            pygame.draw.line(self.screen, (30, 50, 35), 
                           (cell_x, 0),
                           (cell_x, HEIGHT), border_thickness)
        
        # Draw all horizontal lines
        for y in range(GRID_HEIGHT + 1):
            cell_y = y * CELL_SIZE
            pygame.draw.line(self.screen, (30, 50, 35),
                           (0, cell_y),
                           (WIDTH, cell_y), border_thickness)

    def draw_cartoony_food(self, position):
        """Draw food as a cute apple - aligned exactly with hitbox position"""
        x, y = position
        segment_size = CELL_SIZE
        draw_x = x
        draw_y = y
        center_x = x + segment_size // 2
        center_y = y + segment_size // 2
        
        # Draw shadow
        pygame.draw.rect(self.screen, (20, 20, 20), (draw_x + 2, draw_y + 2, segment_size, segment_size))
        
        # Draw apple body
        pygame.draw.rect(self.screen, APPLE_RED, (draw_x, draw_y, segment_size, segment_size))
        pygame.draw.rect(self.screen, APPLE_DARK_RED, (draw_x, draw_y, segment_size, segment_size), 2)
        
        # Draw highlight
        pygame.draw.circle(self.screen, (255, 150, 150), (center_x - 8, center_y - 8), segment_size // 4)
        
        # Draw leaf/stem at top
        leaf_points = [
            (center_x, draw_y),
            (center_x - 6, draw_y - 4),
            (center_x + 4, draw_y - 2)
        ]
        pygame.draw.polygon(self.screen, (0, 200, 0), leaf_points)
        pygame.draw.line(self.screen, (0, 100, 0), (center_x, draw_y), (center_x, draw_y + 4), 2)

    def draw_cartoony_powerup(self, position, time):
        """Draw power-up as a sparkly star - aligned exactly with hitbox position"""
        x, y = position
        segment_size = CELL_SIZE
        draw_x = x
        draw_y = y
        center_x = x + segment_size // 2
        center_y = y + segment_size // 2
        radius = segment_size // 2
        
        # Draw shadow
        pygame.draw.rect(self.screen, (20, 20, 20), (draw_x + 2, draw_y + 2, segment_size, segment_size))
        
        # Pulsing effect based on time
        pulse = int(4 * (time % 1000) / 1000)
        
        # Draw glow effect
        for i in range(3):
            glow_radius = radius + pulse + i * 2
            alpha = 50 - i * 15
            glow_surface = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow_surface, (*CYAN, alpha), (glow_radius, glow_radius), glow_radius)
            self.screen.blit(glow_surface, (center_x - glow_radius, center_y - glow_radius))
        
        # Draw star shape
        star_points = []
        outer_radius = radius - 4
        inner_radius = outer_radius // 2
        for i in range(10):
            angle = i * math.pi / 5 - math.pi / 2
            if i % 2 == 0:
                star_points.append((center_x + outer_radius * math.cos(angle),
                                 center_y + outer_radius * math.sin(angle)))
            else:
                star_points.append((center_x + inner_radius * math.cos(angle),
                                 center_y + inner_radius * math.sin(angle)))
        
        pygame.draw.polygon(self.screen, YELLOW, star_points)
        pygame.draw.polygon(self.screen, ORANGE, star_points, 2)
        
        # Draw center sparkle
        pygame.draw.circle(self.screen, WHITE, (center_x, center_y), 4)

    def draw_cartoony_obstacle(self, position):
        """Draw obstacle as a spiky rock - aligned exactly with hitbox position"""
        x, y = position
        segment_size = CELL_SIZE
        draw_x = x
        draw_y = y
        center_x = x + segment_size // 2
        center_y = y + segment_size // 2
        
        # Draw shadow
        pygame.draw.rect(self.screen, (20, 20, 20), (draw_x + 2, draw_y + 2, segment_size, segment_size))
        
        # Draw main body (dark gray/red)
        pygame.draw.rect(self.screen, (100, 50, 50), (draw_x, draw_y, segment_size, segment_size))
        pygame.draw.rect(self.screen, (150, 75, 75), (draw_x, draw_y, segment_size, segment_size), 2)
        
        # Draw spikes on corners (small triangles)
        spike_size = 6

    def draw_wall(self, wall_positions):
        """Draw wall segments"""
        for position in wall_positions:
            x, y = position
            pygame.draw.rect(self.screen, (100, 100, 100), (x, y, CELL_SIZE, CELL_SIZE))
            pygame.draw.rect(self.screen, (150, 150, 150), (x, y, CELL_SIZE, CELL_SIZE), 2)