# main.py
import pygame
from constants import *
from game_state import GameState 
from renderer import GameRenderer
from shop import Shop

class Game:
    def __init__(self):
        """Initialize the game and all its components."""
        # Initialize Pygame
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Super Snakes")
        self.clock = pygame.time.Clock()

        # Initialize game components
        self.game_state = GameState()
        self.renderer = GameRenderer(self.screen)
        self.shop = Shop(self.game_state)
        
        # Initialize timing variables
        self.last_update = pygame.time.get_ticks()
        self.current_time = pygame.time.get_ticks()

    def handle_game_controls(self, event):
        """Handle controls during active gameplay."""
        if event.key == pygame.K_UP:
            self.game_state.snake.set_direction("UP")
        elif event.key == pygame.K_DOWN:
            self.game_state.snake.set_direction("DOWN")
        elif event.key == pygame.K_LEFT:
            self.game_state.snake.set_direction("LEFT")
        elif event.key == pygame.K_RIGHT:
            self.game_state.snake.set_direction("RIGHT")
        elif event.key == pygame.K_ESCAPE:
            self.game_state.game_active = False

    def handle_menu_controls(self, event):
        """Handle controls in the menu state."""
        if event.key == pygame.K_SPACE and not self.game_state.in_shop:
            self.game_state.reset_game()
            self.game_state.game_active = True
            self.last_update = self.current_time
        elif event.key == pygame.K_s:
            self.game_state.in_shop = not self.game_state.in_shop

    def handle_shop_controls(self, event):
        """Handle controls in the shop menu."""
        if event.key == pygame.K_1:
            self.shop.purchase_upgrade("speed_boost")
        elif event.key == pygame.K_2:
            self.shop.purchase_upgrade("starting_length")
        elif event.key == pygame.K_3:
            self.shop.purchase_upgrade("powerup_duration")
        elif event.key == pygame.K_4:
            self.shop.purchase_upgrade("double_money")
        
    def handle_input(self):
        """Process all input events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if self.game_state.game_active:
                    self.handle_game_controls(event)
                else:
                    self.handle_menu_controls(event)
                    if self.game_state.in_shop:
                        self.handle_shop_controls(event)
        return True

    def update(self):
        """Update game state."""
        self.current_time = pygame.time.get_ticks()
        
        if not self.game_state.game_active:
            return

        delta_time = self.current_time - self.last_update
        update_interval = 1000 / self.game_state.get_current_speed()
        
        if delta_time >= update_interval:
            self.game_state.update(delta_time)
            self.game_state.snake.move()
            if not self.game_state.check_collisions():
                self.game_state.game_active = False
            self.last_update = self.current_time - (delta_time % update_interval)

    def render(self):
        """Render the current game state."""
        # Clear screen
        self.screen.fill(GAME_BG if self.game_state.game_active else MENU_BG)
        
        # Draw appropriate screen based on game state
        if self.game_state.game_active:
            self.renderer.draw_game(self.game_state)
            self.renderer.draw_hud(self.game_state)
        else:
            if self.game_state.in_shop:
                self.renderer.draw_shop(self.game_state, self.shop)
            else:
                self.renderer.draw_menu(self.game_state)

        # Update display
        pygame.display.flip()

    def run(self):
        """Main game loop."""
        running = True
        while running:
            running = self.handle_input()
            self.update()
            self.render()
            self.clock.tick(TARGET_FPS)

        pygame.quit()

def main():
    game = Game()
    game.run()

if __name__ == "__main__":
    main()
