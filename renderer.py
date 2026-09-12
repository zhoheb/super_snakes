import pygame
import math
from constants import (
    WIDTH, HEIGHT, CELL_SIZE, GRID_WIDTH, GRID_HEIGHT,
    WHITE, BLACK, CYAN, YELLOW, ORANGE,
    APPLE_RED, APPLE_DARK_RED,
    FOOD_FADE_DURATION_MS, MENU_FADE_DURATION_MS,
    START_SCREEN_BG_TOP, START_SCREEN_BG_BOTTOM, START_PANEL_BG, START_PANEL_BORDER,
    TITLE_FILL_COLOR, TITLE_OUTLINE_COLOR, TITLE_SHADOW_COLOR,
    BUTTON_START_COLOR, BUTTON_START_HOVER_COLOR, BUTTON_START_BORDER, BUTTON_START_TEXT_COLOR,
    BUTTON_SHOP_COLOR, BUTTON_SHOP_HOVER_COLOR, BUTTON_SHOP_BORDER, BUTTON_SHOP_TEXT_COLOR,
    BUTTON_DISABLED_COLOR, BUTTON_DISABLED_BORDER, BUTTON_DISABLED_TEXT_COLOR,
    BUTTON_BACK_COLOR, BUTTON_BACK_HOVER_COLOR, BUTTON_BACK_BORDER, BUTTON_BACK_TEXT_COLOR,
    DECORATIVE_SNAKE_COLOR, DECORATIVE_SNAKE_HEAD_COLOR,
    GAME_BG_TOP, GAME_BG_BOTTOM, SNAKE_HEAD_COLOR, SNAKE_BODY_COLOR,
    SNAKE_OUTLINE_COLOR, SNAKE_HIGHLIGHT_COLOR, FOOD_GLOW_COLOR, HUD_MONEY_COLOR,
    DEV_MODE,
)
from button import Button
from levels import TOTAL_LEVELS, WORLDS

SHADOW_COLOR = (20, 20, 20)

# Shared title position - both the main menu and mode-select screen anchor
# their title here, and mode-select derives its subtitle/card positions
# from this same value (see _build_mode_select_layout) so they stay in sync.
MODE_SELECT_TITLE_CENTER_Y = 100

# Walls/obstacles share the snake's flat rounded-cartoon construction
# (fill + outline + corner highlight); only the color differs, to keep
# one consistent art style across the board while staying distinguishable.
WALL_BODY_COLOR = (120, 122, 132)
WALL_BORDER_COLOR = (70, 72, 82)
WALL_HIGHLIGHT_COLOR = (185, 187, 195)
OBSTACLE_BODY_COLOR = (175, 75, 65)
OBSTACLE_BORDER_COLOR = (110, 45, 40)
OBSTACLE_HIGHLIGHT_COLOR = (225, 140, 120)

# "reach_goal" objective's target tile: same flat rounded-cartoon
# construction, gold/checkered so it reads unmistakably as a destination.
GOAL_TILE_COLOR = (250, 210, 90)
GOAL_TILE_BORDER_COLOR = (170, 130, 30)
GOAL_FLAG_COLOR = (230, 60, 60)
GOAL_POLE_COLOR = (90, 70, 40)

SNAKE_CORNER_RADIUS = 8
FOOD_GLOW_RADIUS = 26

# Checkerboard tint applied to alternating cells (replaces hard grid
# lines) and the vignette's darkest corner alpha - both kept low so the
# board reads as clean, not busy.
CHECKERBOARD_TINT_ALPHA = 16
VIGNETTE_MAX_ALPHA = 45


def _lerp(start, end, t):
    return start + (end - start) * t


class GameRenderer:
    def __init__(self, screen, shop):
        self.screen = screen
        self.font = pygame.font.SysFont("Arial", 16)
        self.big_font = pygame.font.SysFont("Arial", 32)
        self.title_font = pygame.font.SysFont("Arial", 54, bold=True)
        self.button_font = pygame.font.SysFont("Arial", 22, bold=True)
        self.panel_label_font = pygame.font.SysFont("Arial", 13, bold=True)

        # The whole gameplay background (gradient + checkerboard + vignette)
        # never changes, so it's pre-rendered once instead of being redrawn
        # every single frame.
        self.game_background_surface = self._build_game_background()

        # Start-menu layout: buttons centered to the right of the info panel,
        # comfortably clear of the title above them.
        button_width, button_height = 240, 58
        button_x = WIDTH // 2 - button_width // 2
        self.start_button = Button((button_x, 250, button_width, button_height), "Start Game")
        self.shop_button = Button((button_x, 250 + button_height + 22, button_width, button_height - 6), "Shop")

        # Free Play's main menu also gets a Back button, to return to
        # mode-select, using the same bottom-left slot as the shop/level
        # screens' Back buttons for a consistent screen "exit" location.
        self.menu_back_button = Button((24, HEIGHT - 80, 140, 46), "Back")

        self.panel_rect = pygame.Rect(24, 150, 230, 280)
        self.panel_bg_surface = self._build_panel_background(self.panel_rect)
        self.menu_background_surface = self._build_menu_background()

        self._build_shop_layout(shop)
        self._build_mode_select_layout()
        self._build_level_select_layout()
        self._build_world_select_layout()

        # One background per world, baked once here (not per frame/per level
        # load) from that world's theme (see levels.WORLD_THEMES). Levels
        # mode picks the entry matching game_state.current_world_number;
        # Free Play/mode-select/shop always use the plain surfaces above,
        # so their visuals are unaffected by this.
        self.world_game_backgrounds = {
            world.number: self._build_game_background(world.theme["game_bg_top"], world.theme["game_bg_bottom"])
            for world in WORLDS
        }
        self.world_menu_backgrounds = {
            world.number: self._build_menu_background(world.theme["menu_bg_top"], world.theme["menu_bg_bottom"])
            for world in WORLDS
        }

        # HUD backdrop: same translucent card language as the menu's info panel.
        self.hud_panel_rect = pygame.Rect(10, 10, 170, 58)
        self.hud_panel_surface = self._build_panel_background(pygame.Rect(0, 0, 170, 58))

        self.food_glow_surface = self._build_glow_surface(FOOD_GLOW_RADIUS, FOOD_GLOW_COLOR, 90)

    def _build_shop_layout(self, shop):
        """Build the shop screen's upgrade cards and buttons once, from the
        shop's real upgrade keys (not a hardcoded list) so this stays correct
        if upgrades are ever added or removed."""
        card_width, card_height, card_gap = 680, 80, 12
        card_x = (WIDTH - card_width) // 2
        card_start_y = 140
        buy_button_width, buy_button_height = 120, 48

        self.shop_card_rects = {}
        self.shop_upgrade_buttons = {}
        for i, upgrade_type in enumerate(shop.upgrade_names):
            card_rect = pygame.Rect(card_x, card_start_y + i * (card_height + card_gap),
                                     card_width, card_height)
            self.shop_card_rects[upgrade_type] = card_rect

            buy_rect = pygame.Rect(
                card_rect.right - 20 - buy_button_width,
                card_rect.centery - buy_button_height // 2,
                buy_button_width, buy_button_height,
            )
            self.shop_upgrade_buttons[upgrade_type] = Button(buy_rect, "Buy")

        self.shop_card_bg_surface = self._build_panel_background(pygame.Rect(0, 0, card_width, card_height))
        self.shop_back_button = Button((24, HEIGHT - 80, 140, 46), "Back")

    def _build_mode_select_layout(self):
        """Two large mode cards, side by side and centered - the very first
        screen the player sees.

        Vertical position is computed top-down (title -> subtitle -> cards),
        each anchored to the actual rendered height of the element above it
        plus a fixed gap, rather than each element using its own independent
        hardcoded y-value. That was the cause of a previous bug where the
        subtitle and cards were positioned from unrelated formulas and ended
        up overlapping; deriving each y from the previous element's bottom
        edge makes that class of bug structurally impossible.
        """
        # Small fudge factor: the title is rendered with an outline (±2px)
        # and a drop shadow (+4/+5px) around the base glyphs, so its true
        # visual bottom sits a few pixels below title_font's own metrics.
        title_outline_padding = 6
        title_bottom = MODE_SELECT_TITLE_CENTER_Y + self.title_font.get_height() // 2 + title_outline_padding

        subtitle_gap = 36
        self.mode_select_subtitle_center_y = title_bottom + subtitle_gap + self.big_font.get_height() // 2
        subtitle_bottom = self.mode_select_subtitle_center_y + self.big_font.get_height() // 2

        cards_gap = 50
        card_w, card_h, gap = 260, 220, 40
        total_w = card_w * 2 + gap
        x = (WIDTH - total_w) // 2
        y = subtitle_bottom + cards_gap
        self.free_play_card = Button((x, y, card_w, card_h), "Free Play")
        self.levels_card = Button((x + card_w + gap, y, card_w, card_h), "Levels")

    def _build_level_select_layout(self):
        """A 5x2 grid of level tiles, numbered 1-10, plus a Back button in
        the same bottom-left slot used by the shop/menu Back buttons."""
        cols = 5
        tile_w, tile_h, gap = 120, 120, 24
        total_w = cols * tile_w + (cols - 1) * gap
        start_x = (WIDTH - total_w) // 2
        start_y = 170

        self.level_buttons = {}
        for i in range(TOTAL_LEVELS):
            row, col = divmod(i, cols)
            tile_x = start_x + col * (tile_w + gap)
            tile_y = start_y + row * (tile_h + gap)
            level_number = i + 1
            self.level_buttons[level_number] = Button((tile_x, tile_y, tile_w, tile_h), str(level_number))

        self.level_select_back_button = Button((24, HEIGHT - 80, 140, 46), "Back")

        # Secondary navigation action (not "play"), so it sits opposite the
        # Back button in the bottom-right corner and is drawn with the
        # "secondary" blue button family (same one Shop/completed-level
        # tiles use) rather than the primary orange Start/level color.
        self.worlds_button = Button((WIDTH - 24 - 140, HEIGHT - 80, 140, 46), "Worlds")

        # TEMP: dev-only skip button (see constants.DEV_MODE). Small and
        # tucked in the top-right corner, away from the main level grid, so
        # it reads as a debug affordance rather than part of the real UI.
        self.dev_skip_button = Button((WIDTH - 24 - 110, 16, 110, 26), "[DEV] Skip >>")

    def _build_world_select_layout(self):
        """Popup overlay listing available worlds, opened from the
        level-select screen's Worlds button."""
        card_w, card_h, gap = 170, 190, 24
        total_w = card_w * len(WORLDS) + gap * (len(WORLDS) - 1)
        panel_w, panel_h = total_w + 80, card_h + 170

        self.world_select_panel_rect = pygame.Rect(0, 0, panel_w, panel_h)
        self.world_select_panel_rect.center = (WIDTH // 2, HEIGHT // 2)
        self.world_select_panel_bg = self._build_panel_background(self.world_select_panel_rect)

        cards_start_x = self.world_select_panel_rect.left + (panel_w - total_w) // 2
        cards_y = self.world_select_panel_rect.top + 90

        self.world_buttons = {}
        for i, world in enumerate(WORLDS):
            x = cards_start_x + i * (card_w + gap)
            self.world_buttons[world.number] = Button((x, cards_y, card_w, card_h), world.name)

        back_w, back_h = 140, 46
        back_x = self.world_select_panel_rect.centerx - back_w // 2
        back_y = self.world_select_panel_rect.bottom - back_h - 20
        self.world_select_back_button = Button((back_x, back_y, back_w, back_h), "Back")

    def _build_game_background(self, top_color=GAME_BG_TOP, bottom_color=GAME_BG_BOTTOM):
        """The full gameplay backdrop, baked once and blitted as a single
        surface every frame: a subtle vertical gradient, a gentle
        checkerboard (replacing hard grid lines) and a soft vignette. Same
        grass-green family as the menu but muted for foreground contrast.

        top_color/bottom_color default to Free Play's original palette;
        Levels mode bakes one extra copy per world (see world_game_backgrounds
        in __init__), each with that world's own theme colors.
        """
        surface = pygame.Surface((WIDTH, HEIGHT))
        for y in range(HEIGHT):
            t = y / HEIGHT
            color = (
                int(_lerp(top_color[0], bottom_color[0], t)),
                int(_lerp(top_color[1], bottom_color[1], t)),
                int(_lerp(top_color[2], bottom_color[2], t)),
            )
            pygame.draw.line(surface, color, (0, y), (WIDTH, y))

        # Gentle checkerboard: a faint tint on alternating cells instead of
        # hard grid lines, so cell boundaries are still readable but calm.
        checker = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for row in range(GRID_HEIGHT):
            for col in range(GRID_WIDTH):
                if (row + col) % 2 == 0:
                    continue
                cell_rect = (col * CELL_SIZE, row * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                pygame.draw.rect(checker, (0, 0, 0, CHECKERBOARD_TINT_ALPHA), cell_rect)
        surface.blit(checker, (0, 0))

        surface.blit(self._build_vignette_surface(VIGNETTE_MAX_ALPHA), (0, 0))
        return surface

    def _build_vignette_surface(self, max_alpha):
        """Soft darkening toward the corners: concentric circles shrinking
        from a full-screen radius down to ~0, each subsequent (smaller,
        lower-alpha) circle overwriting the center so only the corners
        retain the higher alpha. Same technique as _build_glow_surface,
        just inverted. Built once and baked into the cached background."""
        surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        center = (WIDTH // 2, HEIGHT // 2)
        max_radius = int(math.hypot(WIDTH / 2, HEIGHT / 2))
        steps = 40
        for i in range(steps, 0, -1):
            radius = int(max_radius * i / steps)
            alpha = int(max_alpha * (i / steps) ** 2)
            pygame.draw.circle(surface, (0, 0, 0, alpha), center, radius)
        return surface

    def _build_glow_surface(self, radius, color, max_alpha):
        """A soft radial glow, cached once and just blitted each frame
        (rebuilding a per-pixel gradient every frame would be wasteful)."""
        size = radius * 2
        surface = pygame.Surface((size, size), pygame.SRCALPHA)
        for r in range(radius, 0, -1):
            alpha = int(max_alpha * (1 - r / radius) ** 2)
            pygame.draw.circle(surface, (*color, alpha), (radius, radius), r)
        return surface

    def _build_menu_background(self, top_color=START_SCREEN_BG_TOP, bottom_color=START_SCREEN_BG_BOTTOM):
        """Vertical grass-green gradient plus a faint grid overlay, echoing
        the in-game grid for visual continuity. Cached once since it never
        changes between frames.

        top_color/bottom_color default to the shared mode-select/main-menu/
        shop palette; Levels' level-select screen bakes one extra copy per
        world (see world_menu_backgrounds in __init__)."""
        surface = pygame.Surface((WIDTH, HEIGHT))
        for y in range(HEIGHT):
            t = y / HEIGHT
            color = (
                int(_lerp(top_color[0], bottom_color[0], t)),
                int(_lerp(top_color[1], bottom_color[1], t)),
                int(_lerp(top_color[2], bottom_color[2], t)),
            )
            pygame.draw.line(surface, color, (0, y), (WIDTH, y))

        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for x in range(0, WIDTH + 1, CELL_SIZE):
            pygame.draw.line(overlay, (255, 255, 255, 10), (x, 0), (x, HEIGHT), 1)
        for y in range(0, HEIGHT + 1, CELL_SIZE):
            pygame.draw.line(overlay, (255, 255, 255, 10), (0, y), (WIDTH, y), 1)
        surface.blit(overlay, (0, 0))

        return surface

    def _build_panel_background(self, rect):
        """Translucent rounded card, cached once at the panel's fixed size."""
        surface = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        local_rect = pygame.Rect(0, 0, rect.width, rect.height)
        pygame.draw.rect(surface, START_PANEL_BG, local_rect, border_radius=16)
        pygame.draw.rect(surface, START_PANEL_BORDER, local_rect, width=2, border_radius=16)
        return surface

    # ------------------------------------------------------------------
    # Screens
    # ------------------------------------------------------------------

    def draw_game(self, game_state, move_progress, current_time):
        """Draw the main game screen.

        move_progress is 0..1 representing how far we are between the last
        logic tick and the next one, used to interpolate smooth motion.
        """
        if game_state.mode == "levels":
            background = self.world_game_backgrounds.get(game_state.current_world_number, self.game_background_surface)
        else:
            background = self.game_background_surface
        self.screen.blit(background, (0, 0))

        for wall in game_state.walls:
            self.draw_wall(wall.positions)

        for obstacle in game_state.obstacles:
            self.draw_obstacle(obstacle.position)

        if game_state.mode == "levels" and game_state.current_level and game_state.current_level.goal_cell:
            self.draw_goal_tile(game_state.current_level.goal_pixel_position(), current_time)

        self.draw_snake(game_state.snake, move_progress)
        self.draw_food(game_state.food, current_time)

        if game_state.powerup:
            self.draw_powerup(game_state.powerup.position, current_time)

    def draw_hud(self, game_state):
        """Draw the heads-up display, styled consistently with the menu's
        info panel (same translucent card + money color)."""
        self.screen.blit(self.hud_panel_surface, self.hud_panel_rect.topleft)

        pad = 14
        x = self.hud_panel_rect.left + pad
        self._draw_left_text(f"Score: {game_state.score}", self.font, WHITE, x, self.hud_panel_rect.top + 10)
        self._draw_left_text(f"Money: ${game_state.money}", self.font, HUD_MONEY_COLOR,
                              x, self.hud_panel_rect.top + 32)

        if game_state.mode == "levels" and game_state.current_level:
            self._draw_level_hud(game_state)

    def _draw_level_hud(self, game_state):
        """Small top-right label shown while playing a level. Reads the
        level's own objective_text() so it stays correct as levels gain
        unique goals (see levels.py's EXTENSION POINT)."""
        level = game_state.current_level
        world = WORLDS[game_state.current_world_number - 1]
        text = f"{world.name} - {level.name}  -  {level.objective_text(game_state)}"
        text_surface = self.font.render(text, True, WHITE)
        text_rect = text_surface.get_rect(topright=(WIDTH - 14, 16))

        pad = 8
        bg_rect = text_rect.inflate(pad * 2, pad * 2)
        bg_surface = pygame.Surface(bg_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(bg_surface, START_PANEL_BG, bg_surface.get_rect(), border_radius=10)
        pygame.draw.rect(bg_surface, START_PANEL_BORDER, bg_surface.get_rect(), width=2, border_radius=10)

        self.screen.blit(bg_surface, bg_rect.topleft)
        self.screen.blit(text_surface, text_rect)

    def draw_mode_select(self, current_time, mouse_pos, mouse_pressed):
        """The very first screen shown on launch: choose Free Play or
        Levels. Same background/title language as the main menu, with two
        large cards standing in for the usual pill buttons."""
        self.free_play_card.refresh_hover(mouse_pos)
        self.levels_card.refresh_hover(mouse_pos)

        self.screen.blit(self.menu_background_surface, (0, 0))
        self._draw_decorative_snake(current_time)
        self._draw_title()

        subtitle_surface = self.big_font.render("Choose a mode", True, WHITE)
        subtitle_rect = subtitle_surface.get_rect(center=(WIDTH // 2, self.mode_select_subtitle_center_y))
        self.screen.blit(subtitle_surface, subtitle_rect)

        self._draw_mode_card(self.free_play_card, BUTTON_START_COLOR, BUTTON_START_HOVER_COLOR,
                              BUTTON_START_BORDER, BUTTON_START_TEXT_COLOR,
                              "Jump straight into", "endless survival play.", mouse_pressed)
        self._draw_mode_card(self.levels_card, BUTTON_SHOP_COLOR, BUTTON_SHOP_HOVER_COLOR,
                              BUTTON_SHOP_BORDER, BUTTON_SHOP_TEXT_COLOR,
                              "Beat hand-crafted", "challenges one by one.", mouse_pressed)

    def _draw_mode_card(self, button, base_color, hover_color, border_color, text_color,
                         subtitle_line1, subtitle_line2, mouse_pressed):
        """A large clickable card - the same shadow/fill/border construction
        as `_draw_button`, just bigger and with a two-line subtitle."""
        rect = button.rect
        fill_color = base_color
        draw_rect = rect

        if button.is_hovered:
            draw_rect = rect.inflate(10, 8)
            fill_color = hover_color
            if mouse_pressed:
                draw_rect = rect.inflate(2, 2)
                fill_color = tuple(max(0, c - 25) for c in fill_color)

        pygame.draw.rect(self.screen, SHADOW_COLOR, draw_rect.move(0, 5), border_radius=20)
        pygame.draw.rect(self.screen, fill_color, draw_rect, border_radius=20)
        pygame.draw.rect(self.screen, border_color, draw_rect, width=3, border_radius=20)

        label = self.button_font.render(button.label, True, text_color)
        label_rect = label.get_rect(center=(draw_rect.centerx, draw_rect.centery - 34))
        self.screen.blit(label, label_rect)

        for i, line in enumerate((subtitle_line1, subtitle_line2)):
            line_surface = self.font.render(line, True, text_color)
            line_rect = line_surface.get_rect(center=(draw_rect.centerx, draw_rect.centery + 6 + i * 20))
            self.screen.blit(line_surface, line_rect)

    def draw_level_select(self, game_state, current_time, mouse_pos, mouse_pressed):
        """The Levels-mode level grid for the currently-selected world: 10
        numbered tiles, locked/unlocked/completed styling driven entirely by
        game_state's per-world progress accessors."""
        for button in self.level_buttons.values():
            button.refresh_hover(mouse_pos)
        self.level_select_back_button.refresh_hover(mouse_pos)
        self.worlds_button.refresh_hover(mouse_pos)
        if DEV_MODE:
            self.dev_skip_button.refresh_hover(mouse_pos)  # TEMP: remove with DEV_MODE

        world = WORLDS[game_state.current_world_number - 1]
        background = self.world_menu_backgrounds.get(world.number, self.menu_background_surface)

        def content():
            self.screen.blit(background, (0, 0))
            self.draw_text(f"SELECT LEVEL - {world.name}", self.big_font, TITLE_FILL_COLOR, -230)

            for level_number, button in self.level_buttons.items():
                self._draw_level_tile(
                    level_number, button, game_state,
                    is_unlocked=game_state.is_level_unlocked(level_number),
                    is_completed=game_state.is_level_completed(level_number),
                    mouse_pressed=mouse_pressed,
                )

            self._draw_button(self.level_select_back_button, BUTTON_BACK_COLOR, BUTTON_BACK_HOVER_COLOR,
                               BUTTON_BACK_BORDER, BUTTON_BACK_TEXT_COLOR, mouse_pressed)
            self._draw_button(self.worlds_button, BUTTON_SHOP_COLOR, BUTTON_SHOP_HOVER_COLOR,
                               BUTTON_SHOP_BORDER, BUTTON_SHOP_TEXT_COLOR, mouse_pressed)
            if DEV_MODE:
                self._draw_dev_skip_button()  # TEMP: remove with DEV_MODE

        self._draw_with_fade(content, game_state.game_over_time, current_time)

    def _draw_dev_skip_button(self):
        """TEMP: dev-only button, styled minimally on purpose (flat, no
        shadow/hover-grow/gradient) so it clearly doesn't belong to the
        polished game UI. Remove alongside constants.DEV_MODE."""
        rect = self.dev_skip_button.rect
        fill = (70, 70, 70) if not self.dev_skip_button.is_hovered else (95, 95, 95)
        pygame.draw.rect(self.screen, fill, rect, border_radius=4)
        pygame.draw.rect(self.screen, (150, 150, 150), rect, width=1, border_radius=4)
        label = self.font.render(self.dev_skip_button.label, True, (230, 200, 120))
        label_rect = label.get_rect(center=rect.center)
        self.screen.blit(label, label_rect)

    def draw_world_select_popup(self, game_state, mouse_pos, mouse_pressed):
        """Semi-transparent overlay + panel listing worlds, drawn on top of
        an already-rendered level-select screen."""
        dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 140))
        self.screen.blit(dim, (0, 0))

        self.screen.blit(self.world_select_panel_bg, self.world_select_panel_rect.topleft)
        title_surface = self.big_font.render("SELECT WORLD", True, TITLE_FILL_COLOR)
        title_rect = title_surface.get_rect(
            midtop=(self.world_select_panel_rect.centerx, self.world_select_panel_rect.top + 24))
        self.screen.blit(title_surface, title_rect)

        for world in WORLDS:
            button = self.world_buttons[world.number]
            button.refresh_hover(mouse_pos)
            self._draw_world_card(
                world, button, game_state,
                is_unlocked=game_state.is_world_unlocked(world.number),
                is_current=world.number == game_state.current_world_number,
                mouse_pressed=mouse_pressed,
            )

        self.world_select_back_button.refresh_hover(mouse_pos)
        self._draw_button(self.world_select_back_button, BUTTON_BACK_COLOR, BUTTON_BACK_HOVER_COLOR,
                           BUTTON_BACK_BORDER, BUTTON_BACK_TEXT_COLOR, mouse_pressed)

    def _draw_world_card(self, world, button, game_state, is_unlocked, is_current, mouse_pressed):
        rect = button.rect

        if not is_unlocked:
            pygame.draw.rect(self.screen, SHADOW_COLOR, rect.move(0, 4), border_radius=16)
            pygame.draw.rect(self.screen, BUTTON_DISABLED_COLOR, rect, border_radius=16)
            pygame.draw.rect(self.screen, BUTTON_DISABLED_BORDER, rect, width=3, border_radius=16)
            label = self.button_font.render(world.name, True, BUTTON_DISABLED_TEXT_COLOR)
            label_rect = label.get_rect(center=(rect.centerx, rect.centery - 26))
            self.screen.blit(label, label_rect)
            self._draw_lock_icon((rect.centerx, rect.centery + 26))
            return

        base_color, hover_color = BUTTON_START_COLOR, BUTTON_START_HOVER_COLOR
        border_color, text_color = BUTTON_START_BORDER, BUTTON_START_TEXT_COLOR

        fill_color = base_color
        draw_rect = rect
        if button.is_hovered:
            draw_rect = rect.inflate(8, 6)
            fill_color = hover_color
            if mouse_pressed:
                draw_rect = rect.inflate(2, 2)
                fill_color = tuple(max(0, c - 25) for c in fill_color)

        pygame.draw.rect(self.screen, SHADOW_COLOR, draw_rect.move(0, 4), border_radius=16)
        pygame.draw.rect(self.screen, fill_color, draw_rect, border_radius=16)
        pygame.draw.rect(self.screen, border_color, draw_rect, width=5 if is_current else 3, border_radius=16)

        # Small swatch previewing the world's theme color.
        swatch_rect = pygame.Rect(0, 0, 30, 10)
        swatch_rect.center = (draw_rect.centerx, draw_rect.top + 22)
        pygame.draw.rect(self.screen, world.theme["game_bg_top"], swatch_rect, border_radius=4)

        label = self.button_font.render(world.name, True, text_color)
        label_rect = label.get_rect(center=(draw_rect.centerx, draw_rect.centery - 4))
        self.screen.blit(label, label_rect)

        completed_count = len(game_state.progress.get("worlds", {}).get(str(world.number), {}).get(
            "completed_levels", []))
        progress_surface = self.font.render(f"{completed_count}/{TOTAL_LEVELS} complete", True, text_color)
        progress_rect = progress_surface.get_rect(center=(draw_rect.centerx, draw_rect.centery + 24))
        self.screen.blit(progress_surface, progress_rect)

        if is_current:
            current_surface = self.font.render("Current", True, text_color)
            current_rect = current_surface.get_rect(center=(draw_rect.centerx, draw_rect.bottom - 18))
            self.screen.blit(current_surface, current_rect)

    def _draw_level_tile(self, level_number, button, game_state, is_unlocked, is_completed, mouse_pressed):
        rect = button.rect

        if not is_unlocked:
            pygame.draw.rect(self.screen, SHADOW_COLOR, rect.move(0, 4), border_radius=16)
            pygame.draw.rect(self.screen, BUTTON_DISABLED_COLOR, rect, border_radius=16)
            pygame.draw.rect(self.screen, BUTTON_DISABLED_BORDER, rect, width=3, border_radius=16)
            label = self.button_font.render(str(level_number), True, BUTTON_DISABLED_TEXT_COLOR)
            label_rect = label.get_rect(center=(rect.centerx, rect.centery - 20))
            self.screen.blit(label, label_rect)
            self._draw_lock_icon((rect.centerx, rect.centery + 20))
            return

        # Completed levels use the "secondary" blue button family so
        # progress is readable at a glance; not-yet-completed unlocked
        # levels use the same "primary" orange as Start Game.
        base_color = BUTTON_SHOP_COLOR if is_completed else BUTTON_START_COLOR
        hover_color = BUTTON_SHOP_HOVER_COLOR if is_completed else BUTTON_START_HOVER_COLOR
        border_color = BUTTON_SHOP_BORDER if is_completed else BUTTON_START_BORDER
        text_color = BUTTON_SHOP_TEXT_COLOR if is_completed else BUTTON_START_TEXT_COLOR

        fill_color = base_color
        draw_rect = rect
        if button.is_hovered:
            draw_rect = rect.inflate(8, 6)
            fill_color = hover_color
            if mouse_pressed:
                draw_rect = rect.inflate(2, 2)
                fill_color = tuple(max(0, c - 25) for c in fill_color)

        pygame.draw.rect(self.screen, SHADOW_COLOR, draw_rect.move(0, 4), border_radius=16)
        pygame.draw.rect(self.screen, fill_color, draw_rect, border_radius=16)
        pygame.draw.rect(self.screen, border_color, draw_rect, width=3, border_radius=16)

        label = self.button_font.render(str(level_number), True, text_color)
        label_rect = label.get_rect(center=(draw_rect.centerx, draw_rect.centery - 14))
        self.screen.blit(label, label_rect)

        best = game_state.get_level_high_score(level_number)
        best_text = f"Best: {best}" if best else "Not played"
        best_surface = self.font.render(best_text, True, text_color)
        best_rect = best_surface.get_rect(center=(draw_rect.centerx, draw_rect.centery + 18))
        self.screen.blit(best_surface, best_rect)

        if is_completed:
            self._draw_checkmark((draw_rect.right - 18, draw_rect.top + 18))

    def _draw_lock_icon(self, center):
        """A simple padlock: a rounded body plus an arc shackle, built from
        primitives to match the game's flat-shape art style."""
        cx, cy = center
        body_rect = pygame.Rect(0, 0, 28, 20)
        body_rect.center = (cx, cy + 6)
        pygame.draw.rect(self.screen, BUTTON_DISABLED_TEXT_COLOR, body_rect, border_radius=4)

        shackle_rect = pygame.Rect(0, 0, 18, 20)
        shackle_rect.center = (cx, cy - 4)
        pygame.draw.arc(self.screen, BUTTON_DISABLED_TEXT_COLOR, shackle_rect, 0, math.pi, 3)

    def _draw_checkmark(self, position):
        x, y = position
        pygame.draw.lines(self.screen, WHITE, False,
                           [(x - 9, y), (x - 3, y + 6), (x + 9, y - 8)], 3)

    def draw_menu(self, game_state, current_time, shop, mouse_pos, mouse_pressed):
        """Draw the start/menu screen, fading in after a game-over.

        Clickable Start/Shop buttons are the primary way in; SPACE/S keyboard
        shortcuts keep working and trigger the exact same actions (see main.py).
        """
        self.start_button.refresh_hover(mouse_pos)
        self.shop_button.refresh_hover(mouse_pos)
        self.menu_back_button.refresh_hover(mouse_pos)

        def content():
            self.screen.blit(self.menu_background_surface, (0, 0))
            self._draw_decorative_snake(current_time)
            self._draw_info_panel(game_state, shop)
            self._draw_title()
            self._draw_button(self.start_button, BUTTON_START_COLOR, BUTTON_START_HOVER_COLOR,
                               BUTTON_START_BORDER, BUTTON_START_TEXT_COLOR, mouse_pressed)
            self._draw_button(self.shop_button, BUTTON_SHOP_COLOR, BUTTON_SHOP_HOVER_COLOR,
                               BUTTON_SHOP_BORDER, BUTTON_SHOP_TEXT_COLOR, mouse_pressed)
            self._draw_button(self.menu_back_button, BUTTON_BACK_COLOR, BUTTON_BACK_HOVER_COLOR,
                               BUTTON_BACK_BORDER, BUTTON_BACK_TEXT_COLOR, mouse_pressed)

        self._draw_with_fade(content, game_state.game_over_time, current_time)

    def _draw_title(self):
        """Title with a drop shadow, dark outline, and warm accent fill so
        it pops against the lighter grass-green background."""
        title = "SUPER SNAKES"
        center = (WIDTH // 2, MODE_SELECT_TITLE_CENTER_Y)

        shadow = self.title_font.render(title, True, TITLE_SHADOW_COLOR)
        shadow_rect = shadow.get_rect(center=(center[0] + 4, center[1] + 5))
        self.screen.blit(shadow, shadow_rect)

        outline = self.title_font.render(title, True, TITLE_OUTLINE_COLOR)
        for ox, oy in [(-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, -2), (-2, 2), (2, 2)]:
            outline_rect = outline.get_rect(center=(center[0] + ox, center[1] + oy))
            self.screen.blit(outline, outline_rect)

        fill = self.title_font.render(title, True, TITLE_FILL_COLOR)
        fill_rect = fill.get_rect(center=center)
        self.screen.blit(fill, fill_rect)

    def _draw_button(self, button, base_color, hover_color, border_color, text_color,
                      mouse_pressed, disabled=False):
        rect = button.rect
        fill_color = base_color
        draw_rect = rect

        if not disabled and button.is_hovered:
            draw_rect = rect.inflate(10, 8)
            fill_color = hover_color
            if mouse_pressed:
                # Settle back down for a tactile "pressed" feel.
                draw_rect = rect.inflate(2, 2)
                fill_color = tuple(max(0, c - 25) for c in fill_color)

        pygame.draw.rect(self.screen, SHADOW_COLOR, draw_rect.move(0, 4), border_radius=14)
        pygame.draw.rect(self.screen, fill_color, draw_rect, border_radius=14)
        pygame.draw.rect(self.screen, border_color, draw_rect, width=3, border_radius=14)

        label = self.button_font.render(button.label, True, text_color)
        label_rect = label.get_rect(center=draw_rect.center)
        self.screen.blit(label, label_rect)

    def _draw_info_panel(self, game_state, shop):
        """Left-docked stats card: money, high score, and live shop upgrade
        levels pulled straight from game_state / shop (no hardcoded values)."""
        self.screen.blit(self.panel_bg_surface, self.panel_rect.topleft)

        pad = 18
        x = self.panel_rect.left + pad
        y = self.panel_rect.top + pad
        label_color = (200, 230, 190)

        self._draw_left_text("STATS", self.panel_label_font, label_color, x, y)
        y += 22
        self._draw_left_text(f"High Score: {game_state.free_play_high_score}", self.font, CYAN, x, y)
        y += 24
        self._draw_left_text(f"Money: ${game_state.money}", self.font, (255, 224, 130), x, y)
        y += 34

        self._draw_left_text("UPGRADES", self.panel_label_font, label_color, x, y)
        y += 22
        for upgrade_type, level in game_state.shop_upgrades.items():
            name = shop.upgrade_names[upgrade_type]
            self._draw_left_text(f"{name}: Lv {level}", self.font, WHITE, x, y)
            y += 22

    def _draw_left_text(self, text, font, color, x, y):
        surface = font.render(text, True, color)
        self.screen.blit(surface, (x, y))

    def _draw_decorative_snake(self, current_time):
        """A small idle snake slithering across the lower background.
        Purely decorative (no gameplay meaning); a handful of circle draws
        per frame is negligible cost."""
        t = current_time / 1000.0
        segment_count = 9
        segment_gap = 16
        base_y = HEIGHT - 70
        amplitude = 16

        head_x = (current_time / 18) % (WIDTH + 220) - 110
        for i in range(segment_count):
            seg_x = head_x - i * segment_gap
            seg_y = base_y + 8 + amplitude * math.sin(seg_x * 0.045 + t * 1.5)
            radius = 13 if i == 0 else 10
            color = DECORATIVE_SNAKE_HEAD_COLOR if i == 0 else DECORATIVE_SNAKE_COLOR
            pygame.draw.circle(self.screen, color, (int(seg_x), int(seg_y)), radius)

    def draw_shop(self, game_state, shop, mouse_pos, mouse_pressed):
        """Draw the shop screen: a clickable card per upgrade (name, level,
        cost, Buy button) plus a distinct Back button. Same background and
        button language as the main menu for visual consistency."""
        for button in self.shop_upgrade_buttons.values():
            button.refresh_hover(mouse_pos)
        self.shop_back_button.refresh_hover(mouse_pos)

        self.screen.blit(self.menu_background_surface, (0, 0))
        self.draw_text("ITEM SHOP", self.big_font, TITLE_FILL_COLOR, -230)
        self.draw_text(f"Money: ${game_state.money}", self.font, HUD_MONEY_COLOR, -195)

        for upgrade_type, card_rect in self.shop_card_rects.items():
            self._draw_upgrade_card(upgrade_type, card_rect, game_state, shop, mouse_pressed)

        self._draw_button(self.shop_back_button, BUTTON_BACK_COLOR, BUTTON_BACK_HOVER_COLOR,
                           BUTTON_BACK_BORDER, BUTTON_BACK_TEXT_COLOR, mouse_pressed)

    def _draw_upgrade_card(self, upgrade_type, card_rect, game_state, shop, mouse_pressed):
        self.screen.blit(self.shop_card_bg_surface, card_rect.topleft)

        level = game_state.shop_upgrades[upgrade_type]
        cost = shop.get_upgrade_cost(upgrade_type)
        can_afford = shop.can_afford_upgrade(upgrade_type)
        name = shop.upgrade_names[upgrade_type]

        pad = 20
        self._draw_left_text(name, self.button_font, WHITE, card_rect.left + pad, card_rect.top + 14)
        self._draw_left_text(f"Level {level}   ·   Cost: ${cost}", self.font, (200, 230, 190),
                              card_rect.left + pad, card_rect.top + 46)

        button = self.shop_upgrade_buttons[upgrade_type]
        if can_afford:
            self._draw_button(button, BUTTON_START_COLOR, BUTTON_START_HOVER_COLOR,
                               BUTTON_START_BORDER, BUTTON_START_TEXT_COLOR, mouse_pressed)
        else:
            self._draw_button(button, BUTTON_DISABLED_COLOR, BUTTON_DISABLED_COLOR,
                               BUTTON_DISABLED_BORDER, BUTTON_DISABLED_TEXT_COLOR,
                               mouse_pressed, disabled=True)

    # ------------------------------------------------------------------
    # Shared helpers
    # ------------------------------------------------------------------

    def draw_text(self, text, font, color, y_offset=0):
        try:
            surface = font.render(text, True, color)
            rect = surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 + y_offset))
            self.screen.blit(surface, rect)
        except pygame.error:
            pass  # Fail silently if text rendering fails

    def _draw_with_fade(self, draw_content, fade_start_time, current_time):
        """Render draw_content() at full opacity, unless fade_start_time is
        recent, in which case it fades in over MENU_FADE_DURATION_MS."""
        if fade_start_time is None:
            draw_content()
            return

        elapsed = current_time - fade_start_time
        if elapsed >= MENU_FADE_DURATION_MS:
            draw_content()
            return

        alpha = max(0, min(255, int(255 * elapsed / MENU_FADE_DURATION_MS)))
        temp_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        real_screen = self.screen
        self.screen = temp_surface
        try:
            draw_content()
        finally:
            self.screen = real_screen
        temp_surface.set_alpha(alpha)
        self.screen.blit(temp_surface, (0, 0))

    # ------------------------------------------------------------------
    # Entities
    # ------------------------------------------------------------------

    def draw_snake(self, snake, move_progress):
        """Draw the snake, interpolating each segment between its previous
        and current grid cell so movement reads as smooth motion rather
        than a per-tick snap."""
        prev_body = snake.prev_body
        body = list(snake.body)

        for i, segment in enumerate(body):
            prev_segment = prev_body[i] if i < len(prev_body) else segment
            draw_x = _lerp(prev_segment[0], segment[0], move_progress)
            draw_y = _lerp(prev_segment[1], segment[1], move_progress)
            corners = self._segment_corner_radii(body, i)
            self._draw_snake_segment(draw_x, draw_y, is_head=(i == 0), direction=snake.direction, corners=corners)

    def _segment_corner_radii(self, body, i):
        """Only round the corners that don't touch a neighboring segment
        (based on the actual grid adjacency, not the interpolated draw
        position), so consecutive segments read as one smooth continuous
        body instead of showing a notch at every seam."""
        connected_sides = set()
        current = body[i]

        if i > 0:
            prev_seg = body[i - 1]
            dx, dy = current[0] - prev_seg[0], current[1] - prev_seg[1]
            if dx > 0:
                connected_sides.add("left")
            elif dx < 0:
                connected_sides.add("right")
            if dy > 0:
                connected_sides.add("top")
            elif dy < 0:
                connected_sides.add("bottom")

        if i < len(body) - 1:
            next_seg = body[i + 1]
            dx, dy = next_seg[0] - current[0], next_seg[1] - current[1]
            if dx > 0:
                connected_sides.add("right")
            elif dx < 0:
                connected_sides.add("left")
            if dy > 0:
                connected_sides.add("bottom")
            elif dy < 0:
                connected_sides.add("top")

        r = SNAKE_CORNER_RADIUS
        return {
            "top_left": 0 if ("top" in connected_sides or "left" in connected_sides) else r,
            "top_right": 0 if ("top" in connected_sides or "right" in connected_sides) else r,
            "bottom_left": 0 if ("bottom" in connected_sides or "left" in connected_sides) else r,
            "bottom_right": 0 if ("bottom" in connected_sides or "right" in connected_sides) else r,
        }

    def _draw_snake_segment(self, draw_x, draw_y, is_head, direction, corners):
        segment_size = CELL_SIZE
        center_x = draw_x + segment_size // 2
        center_y = draw_y + segment_size // 2
        rect = (draw_x, draw_y, segment_size, segment_size)
        radius_kwargs = dict(
            border_top_left_radius=corners["top_left"],
            border_top_right_radius=corners["top_right"],
            border_bottom_left_radius=corners["bottom_left"],
            border_bottom_right_radius=corners["bottom_right"],
        )

        pygame.draw.rect(self.screen, SHADOW_COLOR, (draw_x + 2, draw_y + 2, segment_size, segment_size),
                          **radius_kwargs)

        if is_head:
            pygame.draw.rect(self.screen, SNAKE_HEAD_COLOR, rect, **radius_kwargs)
            pygame.draw.rect(self.screen, SNAKE_OUTLINE_COLOR, rect, width=2, **radius_kwargs)
            self._draw_snake_eyes(center_x, center_y, direction)
        else:
            pygame.draw.rect(self.screen, SNAKE_BODY_COLOR, rect, **radius_kwargs)
            pygame.draw.rect(self.screen, SNAKE_OUTLINE_COLOR, rect, width=2, **radius_kwargs)
            pygame.draw.rect(self.screen, SNAKE_HIGHLIGHT_COLOR,
                              (draw_x + 4, draw_y + 4, segment_size // 3, segment_size // 3),
                              border_radius=3)

    def _draw_snake_eyes(self, center_x, center_y, direction):
        eye_size = 5
        eye_offsets = {
            "RIGHT": ((12, -8), (12, 8)),
            "LEFT": ((-12, -8), (-12, 8)),
            "UP": ((-8, -12), (8, -12)),
            "DOWN": ((-8, 12), (8, 12)),
        }
        pupil_offsets = {
            "RIGHT": ((14, -8), (14, 8)),
            "LEFT": ((-14, -8), (-14, 8)),
            "UP": ((-8, -14), (8, -14)),
            "DOWN": ((-8, 14), (8, 14)),
        }
        for ex, ey in eye_offsets[direction]:
            pygame.draw.circle(self.screen, WHITE, (center_x + ex, center_y + ey), eye_size)
        for px, py in pupil_offsets[direction]:
            pygame.draw.circle(self.screen, BLACK, (center_x + px, center_y + py), 3)

    def draw_food(self, food, current_time):
        """Draw food as a cute apple with a soft glow, popping/fading in
        briefly after spawning. The glow is a cached static surface (just a
        blit) so it costs nothing extra despite being drawn every frame."""
        x, y = food.position
        center_x, center_y = x + CELL_SIZE // 2, y + CELL_SIZE // 2
        self.screen.blit(self.food_glow_surface, (center_x - FOOD_GLOW_RADIUS, center_y - FOOD_GLOW_RADIUS))

        age = current_time - food.spawn_time
        if age >= FOOD_FADE_DURATION_MS:
            self._draw_apple(self.screen, food.position)
            return

        t = max(0.0, min(age / FOOD_FADE_DURATION_MS, 1.0))
        scale = _lerp(0.4, 1.0, t)
        alpha = int(_lerp(80, 255, t))

        temp_surface = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
        self._draw_apple(temp_surface, (0, 0))
        temp_surface.set_alpha(alpha)

        scaled_size = max(1, int(CELL_SIZE * scale))
        scaled_surface = pygame.transform.smoothscale(temp_surface, (scaled_size, scaled_size))

        x, y = food.position
        offset = (CELL_SIZE - scaled_size) // 2
        self.screen.blit(scaled_surface, (x + offset, y + offset))

    def _draw_apple(self, surface, position):
        """A simple round apple: one clean circle + a small stem. No square
        backing or leaf, so it reads unambiguously as a single shape."""
        x, y = position
        segment_size = CELL_SIZE
        center_x = x + segment_size // 2
        center_y = y + segment_size // 2
        radius = segment_size // 2 - 4

        pygame.draw.circle(surface, SHADOW_COLOR, (center_x + 2, center_y + 2), radius)
        pygame.draw.circle(surface, APPLE_RED, (center_x, center_y), radius)
        pygame.draw.circle(surface, APPLE_DARK_RED, (center_x, center_y), radius, 2)
        pygame.draw.circle(surface, (255, 170, 170),
                            (center_x - radius // 3, center_y - radius // 3), radius // 4)

        pygame.draw.line(surface, (90, 60, 20), (center_x, y + 3), (center_x, center_y - radius + 2), 3)

    def draw_powerup(self, position, time):
        """Draw power-up as a sparkly, pulsing star."""
        x, y = position
        segment_size = CELL_SIZE
        draw_x, draw_y = x, y
        center_x = x + segment_size // 2
        center_y = y + segment_size // 2
        radius = segment_size // 2

        pygame.draw.rect(self.screen, SHADOW_COLOR, (draw_x + 2, draw_y + 2, segment_size, segment_size))

        pulse = int(4 * (time % 1000) / 1000)

        for i in range(3):
            glow_radius = radius + pulse + i * 2
            alpha = 50 - i * 15
            glow_surface = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow_surface, (*CYAN, alpha), (glow_radius, glow_radius), glow_radius)
            self.screen.blit(glow_surface, (center_x - glow_radius, center_y - glow_radius))

        star_points = []
        outer_radius = radius - 4
        inner_radius = outer_radius // 2
        for i in range(10):
            angle = i * math.pi / 5 - math.pi / 2
            r = outer_radius if i % 2 == 0 else inner_radius
            star_points.append((center_x + r * math.cos(angle), center_y + r * math.sin(angle)))

        pygame.draw.polygon(self.screen, YELLOW, star_points)
        pygame.draw.polygon(self.screen, ORANGE, star_points, 2)
        pygame.draw.circle(self.screen, WHITE, (center_x, center_y), 4)

    def draw_obstacle(self, position):
        """Flat rounded-corner block with a simple warning mark - same
        cartoon construction as the snake/walls, just recolored for danger."""
        x, y = position
        segment_size = CELL_SIZE
        rect = (x, y, segment_size, segment_size)
        center_x, center_y = x + segment_size // 2, y + segment_size // 2

        pygame.draw.rect(self.screen, SHADOW_COLOR, (x + 2, y + 2, segment_size, segment_size),
                          border_radius=SNAKE_CORNER_RADIUS)
        pygame.draw.rect(self.screen, OBSTACLE_BODY_COLOR, rect, border_radius=SNAKE_CORNER_RADIUS)
        pygame.draw.rect(self.screen, OBSTACLE_BORDER_COLOR, rect, width=2, border_radius=SNAKE_CORNER_RADIUS)
        pygame.draw.rect(self.screen, OBSTACLE_HIGHLIGHT_COLOR,
                          (x + 4, y + 4, segment_size // 3, segment_size // 3), border_radius=3)

        mark_offset = 7
        pygame.draw.line(self.screen, WHITE,
                          (center_x - mark_offset, center_y - mark_offset),
                          (center_x + mark_offset, center_y + mark_offset), 3)
        pygame.draw.line(self.screen, WHITE,
                          (center_x + mark_offset, center_y - mark_offset),
                          (center_x - mark_offset, center_y + mark_offset), 3)

    def draw_wall(self, positions):
        """Flat rounded-corner blocks matching the snake's cartoon style -
        no brick texture, just a solid fill that reads clearly as impassable."""
        for pos in positions:
            x, y = pos
            wall_size = CELL_SIZE
            rect = (x, y, wall_size, wall_size)

            pygame.draw.rect(self.screen, SHADOW_COLOR, (x + 2, y + 2, wall_size, wall_size),
                              border_radius=SNAKE_CORNER_RADIUS)
            pygame.draw.rect(self.screen, WALL_BODY_COLOR, rect, border_radius=SNAKE_CORNER_RADIUS)
            pygame.draw.rect(self.screen, WALL_BORDER_COLOR, rect, width=2, border_radius=SNAKE_CORNER_RADIUS)
            pygame.draw.rect(self.screen, WALL_HIGHLIGHT_COLOR,
                              (x + 4, y + 4, wall_size // 3, wall_size // 3), border_radius=3)

    def draw_goal_tile(self, position, current_time):
        """The "reach_goal" objective's target tile: a gold flat rounded
        tile (same construction as walls/obstacles) topped with a small
        flag, plus a gentle pulsing glow so it reads as a destination, not
        just another block on the board."""
        x, y = position
        tile_size = CELL_SIZE
        center_x, center_y = x + tile_size // 2, y + tile_size // 2

        pulse = 0.5 + 0.5 * math.sin(current_time / 300.0)
        glow_radius = int(tile_size * 0.7 + pulse * 6)
        glow_surface = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow_surface, (*GOAL_TILE_COLOR, 70), (glow_radius, glow_radius), glow_radius)
        self.screen.blit(glow_surface, (center_x - glow_radius, center_y - glow_radius))

        rect = (x, y, tile_size, tile_size)
        pygame.draw.rect(self.screen, SHADOW_COLOR, (x + 2, y + 2, tile_size, tile_size),
                          border_radius=SNAKE_CORNER_RADIUS)
        pygame.draw.rect(self.screen, GOAL_TILE_COLOR, rect, border_radius=SNAKE_CORNER_RADIUS)
        pygame.draw.rect(self.screen, GOAL_TILE_BORDER_COLOR, rect, width=2, border_radius=SNAKE_CORNER_RADIUS)

        pole_x = center_x - 4
        pygame.draw.line(self.screen, GOAL_POLE_COLOR, (pole_x, y + 6), (pole_x, y + tile_size - 6), 3)
        flag_points = [(pole_x, y + 7), (pole_x + 14, y + 12), (pole_x, y + 17)]
        pygame.draw.polygon(self.screen, GOAL_FLAG_COLOR, flag_points)
