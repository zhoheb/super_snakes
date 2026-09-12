# TEMP: developer-only "Skip Level" button on the level-select screen, for
# testing Levels-mode without replaying earlier levels. Set to False (or
# delete this flag and its usages in main.py/renderer.py) to remove before
# release - it's the single switch for the whole feature.
DEV_MODE = True

# Game dimensions and setup
CELL_SIZE = 40
GRID_WIDTH = 20
GRID_HEIGHT = 15
WIDTH = CELL_SIZE * GRID_WIDTH   # 800px
HEIGHT = CELL_SIZE * GRID_HEIGHT  # 600px

# Colors
BLACK = (0, 0, 0)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
BLUE = (0, 0, 255)
WHITE = (255, 255, 255)

# Cartoony colors
DARK_GREEN = (0, 150, 0)
LIGHT_GREEN = (100, 255, 100)
APPLE_RED = (255, 50, 50)
APPLE_DARK_RED = (200, 0, 0)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
PURPLE = (200, 0, 255)
CYAN = (0, 255, 255)

# Game speed
TARGET_FPS = 60            # Render/refresh rate; logic ticks are decoupled from this
BASE_SPEED = 8              # Base snake moves-per-second
SPEED_BOOST_PER_UPGRADE = 2  # Moves-per-second added by each "speed_boost" shop level
POWERUP_SPEED_MULTIPLIER = 1.5  # Multiplier while the speed power-up is active

# Power-up timing
POWERUP_BASE_DURATION_MS = 5000
POWERUP_DURATION_INCREMENT_MS = 1000  # Added per "powerup_duration" shop level

# Spawn cadence (in score points)
OBSTACLE_SPAWN_SCORE_INTERVAL = 5
POWERUP_SPAWN_SCORE_INTERVAL = 10

# Random spawn placement (food/obstacle/powerup rejection sampling)
MAX_SPAWN_ATTEMPTS = 200

# Wall generation
MAX_WALL_CELLS = 15
MIN_WALL_CELLS = 3
MAX_WALL_GEN_ATTEMPTS = 100
WALL_BRANCH_CHANCE = 0.4        # Chance to extend the wall into each open neighbor cell
WALL_SNAKE_BUFFER_CELLS = 2     # Minimum clearance kept around the snake's start position

# Visual effect timing
FOOD_FADE_DURATION_MS = 200     # Food pop-in/fade-in duration after spawning
MENU_FADE_DURATION_MS = 400     # Menu fade-in duration after a game-over transition

# Start-menu palette (also reused by the shop screen's background).
START_SCREEN_BG_TOP = (104, 176, 94)      # fresh grass green
START_SCREEN_BG_BOTTOM = (72, 138, 66)    # subtle darker shade for depth
START_PANEL_BG = (24, 40, 26, 230)        # translucent stats-card background
START_PANEL_BORDER = (150, 205, 130)

TITLE_FILL_COLOR = (255, 232, 150)        # warm accent so the title pops
TITLE_OUTLINE_COLOR = (35, 70, 32)
TITLE_SHADOW_COLOR = (10, 25, 10)

BUTTON_START_COLOR = (232, 168, 58)
BUTTON_START_HOVER_COLOR = (247, 189, 84)
BUTTON_START_BORDER = (140, 96, 24)
BUTTON_START_TEXT_COLOR = (40, 28, 10)

BUTTON_SHOP_COLOR = (66, 148, 176)
BUTTON_SHOP_HOVER_COLOR = (92, 174, 200)
BUTTON_SHOP_BORDER = (28, 84, 104)
BUTTON_SHOP_TEXT_COLOR = (255, 255, 255)

DECORATIVE_SNAKE_COLOR = (60, 120, 56)
DECORATIVE_SNAKE_HEAD_COLOR = (86, 150, 80)

# Gameplay screen palette - same grass-green family as the menu, but muted
# so foreground gameplay elements (snake/food/obstacles) stay readable.
GAME_BG_TOP = (68, 124, 74)
GAME_BG_BOTTOM = (54, 106, 62)

SNAKE_HEAD_COLOR = (150, 235, 110)
SNAKE_BODY_COLOR = (86, 180, 90)
SNAKE_OUTLINE_COLOR = (40, 96, 46)
SNAKE_HIGHLIGHT_COLOR = (190, 250, 150)

FOOD_GLOW_COLOR = (255, 200, 120)
HUD_MONEY_COLOR = (255, 224, 130)  # matches the menu's info-panel money color

# Shop screen: reuses the menu's card/button language, plus a disabled state
# for unaffordable upgrades and a visually distinct "ghost" Back button.
BUTTON_DISABLED_COLOR = (120, 120, 110)
BUTTON_DISABLED_BORDER = (80, 80, 74)
BUTTON_DISABLED_TEXT_COLOR = (200, 200, 195)

BUTTON_BACK_COLOR = (34, 54, 36)
BUTTON_BACK_HOVER_COLOR = (48, 74, 50)
BUTTON_BACK_BORDER = (150, 205, 130)
BUTTON_BACK_TEXT_COLOR = (230, 240, 220)
