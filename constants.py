# Game dimensions and setup
CELL_SIZE = 40  # Larger cell size
GRID_WIDTH = 20  # Keep grid width
GRID_HEIGHT = 15  # Keep grid height
WIDTH = CELL_SIZE * GRID_WIDTH  # 800px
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

# Background colors
GAME_BG = (20, 40, 25)    # Dark green for game background
MENU_BG = (15, 35, 20)    # Slightly darker green for menu

# Game settings
TARGET_FPS = 60           # Smooth rendering at 60 FPS
BASE_SPEED = 8            # Faster base movement speed
SPEED_MULTIPLIER = 1.1    # Smaller speed increase per upgrade to maintain control