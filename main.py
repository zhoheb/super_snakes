# main.py
import pygame
from constants import WIDTH, HEIGHT, TARGET_FPS, DEV_MODE
from game_state import GameState
from levels import WORLDS
from renderer import GameRenderer
from shop import Shop


class Game:
    def __init__(self):
        """Initialize the game and all its components."""
        pygame.init()
        # SCALED lets pygame render at the display's native pixel density
        # (keeps things crisp on high-DPI/Retina screens) while vsync avoids
        # tearing/stutter from presenting out of step with the display.
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), flags=pygame.SCALED, vsync=1)
        pygame.display.set_caption("Super Snakes")
        self.clock = pygame.time.Clock()

        self.game_state = GameState()
        self.shop = Shop(self.game_state)
        # The renderer needs the shop's upgrade keys/names to build the shop
        # screen's cards, so it's constructed after the shop.
        self.renderer = GameRenderer(self.screen, self.shop)

        self.last_update = pygame.time.get_ticks()
        self.current_time = self.last_update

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
            self.game_state.end_game(self.current_time)

    def start_new_round(self):
        """Reset and start a fresh Free Play game. Shared by the SPACE key
        and the "Start Game" button so both trigger the exact same behavior."""
        self.game_state.start_round("free_play")
        self.last_update = self.current_time

    def start_level(self, level_number):
        """Reset and start a level in the currently-selected world, if it's
        actually unlocked."""
        if not self.game_state.is_level_unlocked(level_number):
            return
        world = WORLDS[self.game_state.current_world_number - 1]
        level = world.get_level(level_number)
        self.game_state.start_round("levels", level, self.game_state.current_world_number)
        self.last_update = self.current_time

    def toggle_shop(self):
        """Shared by the S key and the "Shop" button."""
        self.game_state.in_shop = not self.game_state.in_shop

    def go_to_mode_select(self):
        self.game_state.app_screen = "mode_select"
        self.game_state.world_select_open = False

    def go_to_main_menu(self):
        self.game_state.app_screen = "main_menu"

    def go_to_level_select(self):
        self.game_state.app_screen = "level_select"

    def open_world_select(self):
        self.game_state.world_select_open = True

    def handle_world_select_click(self, mouse_pos):
        """Handle mouse clicks inside the Worlds popup."""
        if self.renderer.world_select_back_button.is_clicked(mouse_pos):
            self.game_state.world_select_open = False
            return
        for world_number, button in self.renderer.world_buttons.items():
            if button.is_clicked(mouse_pos) and self.game_state.is_world_unlocked(world_number):
                self.game_state.current_world_number = world_number
                self.game_state.world_select_open = False
                return

    def handle_menu_controls(self, event):
        """Handle controls in the Free Play menu state."""
        if event.key == pygame.K_SPACE:
            self.start_new_round()
        elif event.key == pygame.K_s:
            self.toggle_shop()

    def handle_mode_select_click(self, mouse_pos):
        """Handle mouse clicks on the mode-select screen's two cards."""
        if self.renderer.free_play_card.is_clicked(mouse_pos):
            self.go_to_main_menu()
        elif self.renderer.levels_card.is_clicked(mouse_pos):
            self.go_to_level_select()

    def handle_level_select_click(self, mouse_pos):
        """Handle mouse clicks on the level-select screen's tiles/back/worlds buttons."""
        if self.renderer.level_select_back_button.is_clicked(mouse_pos):
            self.go_to_mode_select()
            return
        if self.renderer.worlds_button.is_clicked(mouse_pos):
            self.open_world_select()
            return
        # TEMP: dev-only skip button, remove alongside constants.DEV_MODE.
        if DEV_MODE and self.renderer.dev_skip_button.is_clicked(mouse_pos):
            self.handle_dev_skip_click()
            return
        for level_number, button in self.renderer.level_buttons.items():
            if self.game_state.is_level_unlocked(level_number) and button.is_clicked(mouse_pos):
                self.start_level(level_number)
                return

    def handle_dev_skip_click(self):
        """TEMP: dev-only. Unlocks and jumps straight into the level after
        the current world's highest unlocked level, bypassing normal
        progress. Remove alongside constants.DEV_MODE before release."""
        next_level = self.game_state.dev_skip_to_next_level()
        self.start_level(next_level)

    def handle_menu_click(self, mouse_pos):
        """Handle mouse clicks on the start/menu screen's buttons."""
        if self.renderer.start_button.is_clicked(mouse_pos):
            self.start_new_round()
        elif self.renderer.shop_button.is_clicked(mouse_pos):
            self.toggle_shop()
        elif self.renderer.menu_back_button.is_clicked(mouse_pos):
            self.go_to_mode_select()

    def handle_shop_click(self, mouse_pos):
        """Handle mouse clicks on the shop screen's upgrade/back buttons."""
        for upgrade_type, button in self.renderer.shop_upgrade_buttons.items():
            if button.is_clicked(mouse_pos):
                self.shop.purchase_upgrade(upgrade_type)
                return
        if self.renderer.shop_back_button.is_clicked(mouse_pos):
            self.toggle_shop()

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
                elif self.game_state.in_shop:
                    self.handle_shop_controls(event)
                    self.handle_menu_controls(event)
                elif self.game_state.app_screen == "main_menu":
                    self.handle_menu_controls(event)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if not self.game_state.game_active:
                    if self.game_state.in_shop:
                        self.handle_shop_click(event.pos)
                    elif self.game_state.app_screen == "mode_select":
                        self.handle_mode_select_click(event.pos)
                    elif self.game_state.app_screen == "level_select":
                        if self.game_state.world_select_open:
                            self.handle_world_select_click(event.pos)
                        else:
                            self.handle_level_select_click(event.pos)
                    else:
                        self.handle_menu_click(event.pos)
        return True

    def update(self):
        """Update game state on a fixed tick, independent of render frame rate."""
        self.current_time = pygame.time.get_ticks()

        if not self.game_state.game_active:
            return

        delta_time = self.current_time - self.last_update
        update_interval = 1000 / self.game_state.get_current_speed()

        if delta_time >= update_interval:
            self.game_state.update(delta_time)
            self.game_state.snake.move()
            if not self.game_state.check_collisions():
                self.game_state.end_game(self.current_time)
            elif self.game_state.check_level_complete():
                self.game_state.complete_level(self.current_time)
            elif self.game_state.check_level_failed():
                self.game_state.end_game(self.current_time)
            self.last_update = self.current_time - (delta_time % update_interval)

    def render(self):
        """Render the current game state."""
        if self.game_state.game_active:
            update_interval = 1000 / self.game_state.get_current_speed()
            progress = (self.current_time - self.last_update) / update_interval
            move_progress = max(0.0, min(progress, 1.0))

            self.renderer.draw_game(self.game_state, move_progress, self.current_time)
            self.renderer.draw_hud(self.game_state)
        else:
            mouse_pos = pygame.mouse.get_pos()
            mouse_pressed = pygame.mouse.get_pressed()[0]
            self._update_cursor(mouse_pos)
            if self.game_state.in_shop:
                self.renderer.draw_shop(self.game_state, self.shop, mouse_pos, mouse_pressed)
            elif self.game_state.app_screen == "mode_select":
                self.renderer.draw_mode_select(self.current_time, mouse_pos, mouse_pressed)
            elif self.game_state.app_screen == "level_select":
                self.renderer.draw_level_select(self.game_state, self.current_time, mouse_pos, mouse_pressed)
                if self.game_state.world_select_open:
                    self.renderer.draw_world_select_popup(self.game_state, mouse_pos, mouse_pressed)
            else:
                self.renderer.draw_menu(self.game_state, self.current_time, self.shop, mouse_pos, mouse_pressed)

        pygame.display.flip()

    def _update_cursor(self, mouse_pos):
        """Show a hand cursor when hovering any clickable menu/shop button."""
        if self.game_state.in_shop:
            buttons = list(self.renderer.shop_upgrade_buttons.values()) + [self.renderer.shop_back_button]
        elif self.game_state.app_screen == "mode_select":
            buttons = [self.renderer.free_play_card, self.renderer.levels_card]
        elif self.game_state.app_screen == "level_select":
            if self.game_state.world_select_open:
                buttons = [
                    button for world_number, button in self.renderer.world_buttons.items()
                    if self.game_state.is_world_unlocked(world_number)
                ] + [self.renderer.world_select_back_button]
            else:
                buttons = [
                    button for level_number, button in self.renderer.level_buttons.items()
                    if self.game_state.is_level_unlocked(level_number)
                ] + [self.renderer.level_select_back_button, self.renderer.worlds_button]
                if DEV_MODE:
                    buttons.append(self.renderer.dev_skip_button)  # TEMP: remove with DEV_MODE
        else:
            buttons = [self.renderer.start_button, self.renderer.shop_button, self.renderer.menu_back_button]

        hovering = any(button.is_clicked(mouse_pos) for button in buttons)
        cursor = pygame.SYSTEM_CURSOR_HAND if hovering else pygame.SYSTEM_CURSOR_ARROW
        try:
            pygame.mouse.set_cursor(cursor)
        except pygame.error:
            pass  # Some drivers/platforms don't support system cursors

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
