from snake import Snake
from food import Food
from powerup import PowerUp
from obstacle import Obstacle
from wall import generate_random_walls
from spawning import compute_reachable_positions
from levels import TOTAL_LEVELS, WORLDS, load_progress, save_progress
from constants import (
    BASE_SPEED, SPEED_BOOST_PER_UPGRADE, POWERUP_SPEED_MULTIPLIER,
    POWERUP_BASE_DURATION_MS, POWERUP_DURATION_INCREMENT_MS,
    OBSTACLE_SPAWN_SCORE_INTERVAL, POWERUP_SPAWN_SCORE_INTERVAL,
    WIDTH, HEIGHT,
)


class GameState:
    def __init__(self):
        self.money = 0
        self.game_active = False
        self.in_shop = False
        self.game_over_time = None  # Timestamp of the last game-over, for menu fade-in

        # Screen shown when not actively playing and not in the shop:
        # "mode_select" -> "main_menu" (Free Play) or "level_select" (Levels).
        # Left unchanged when a round starts, so ending a round (win, lose,
        # or ESC) naturally returns to whichever screen launched it.
        self.app_screen = "mode_select"
        self.mode = None            # "free_play" or "levels", set by start_round()
        self.current_level = None   # The active levels.Level, when mode == "levels"

        # Which world's level grid is being browsed/played. Persists across
        # navigation (same pattern as app_screen) so returning from a level
        # lands back on the same world's level-select screen.
        self.current_world_number = 1
        self.world_select_open = False  # Whether the Worlds popup is showing over level_select

        # Levels-mode unlock/completion progress and per-mode high scores,
        # persisted to disk (see levels.py) so they survive relaunches.
        self.progress = load_progress()

        self.shop_upgrades = {
            "speed_boost": 0,       # Number of speed upgrades purchased
            "starting_length": 0,   # Number of starting length upgrades
            "powerup_duration": 0,  # Number of power-up duration upgrades
            "double_money": 0,      # Double money multiplier level
        }
        self.reset_game()

    @property
    def free_play_high_score(self):
        return self.progress.get("free_play_high_score", 0)

    def _world_progress(self, world_number=None):
        """Progress dict for one world, created with sensible defaults on
        first access (only World 1 starts with Level 1 pre-unlocked)."""
        world_number = self.current_world_number if world_number is None else world_number
        key = str(world_number)
        worlds = self.progress.setdefault("worlds", {})
        if key not in worlds:
            worlds[key] = {
                "unlocked_levels": [1] if world_number == 1 else [],
                "completed_levels": [],
                "level_high_scores": {},
            }
        return worlds[key]

    def is_world_unlocked(self, world_number):
        return world_number in self.progress.get("unlocked_worlds", [1])

    def is_level_unlocked(self, level_number, world_number=None):
        return level_number in self._world_progress(world_number)["unlocked_levels"]

    def is_level_completed(self, level_number, world_number=None):
        return level_number in self._world_progress(world_number)["completed_levels"]

    def get_level_high_score(self, level_number, world_number=None):
        return self._world_progress(world_number)["level_high_scores"].get(str(level_number), 0)

    def start_round(self, mode, level=None, world_number=None):
        """Begin a fresh round. Shared by Free Play's Start button and
        Levels' level tiles so both go through the exact same setup."""
        self.in_shop = False
        self.mode = mode
        self.current_level = level
        if world_number is not None:
            self.current_world_number = world_number
        self.reset_game()
        self.game_active = True

    def get_current_speed(self):
        """Get the current speed of the snake based on powerups and upgrades"""
        speed = BASE_SPEED + self.shop_upgrades["speed_boost"] * SPEED_BOOST_PER_UPGRADE
        if self.powerup_active:
            speed *= POWERUP_SPEED_MULTIPLIER
        return speed

    def reset_game(self):
        """Reset the game state for a new round."""
        self.snake = Snake()

        if self.mode == "levels" and self.current_level is not None:
            # Hand-designed, fixed-for-the-round layout (see levels.py).
            self.walls = self.current_level.build_walls()
        else:
            self.walls = generate_random_walls(self.snake.body, None, None, [])

        self.wall_positions = set()
        for wall in self.walls:
            self.wall_positions.update(wall.positions)

        # Levels-mode walls don't change mid-round, so the region actually
        # reachable from the snake is computed once here (not per spawn or
        # per frame) and reused for every food/obstacle/power-up placement
        # this round, guaranteeing they never land in a walled-off pocket.
        if self.mode == "levels":
            self.reachable_positions = compute_reachable_positions(self.snake.body[0], self.wall_positions)
            if self.current_level is not None and self.current_level.goal_cell is not None:
                # Keep the goal tile free of food/obstacles/power-ups so its
                # marker stays visually unambiguous.
                self.reachable_positions = self.reachable_positions - {self.current_level.goal_pixel_position()}
        else:
            self.reachable_positions = None

        self.food = Food(self.snake.body, self.wall_positions, self.reachable_positions)
        self.obstacles = []
        self.obstacle_positions = set()
        self.powerup = None
        self.powerup_active = False
        self.powerup_timer = 0
        self.score = 0
        self.level_elapsed_ms = 0  # Time survived this round, in ms (levels-mode timed objectives)

    def end_game(self, current_time):
        """Transition out of active gameplay (a loss/quit) and record the
        high score for whichever mode was being played."""
        self.game_active = False
        self._record_high_score()
        self.game_over_time = current_time

    def check_level_complete(self):
        """LEVEL EXTENSION POINT: called every tick while a level is in
        progress. Delegates to the current Level's own check_complete hook
        (see levels.py), so per-level objectives never need to branch here."""
        return (
            self.mode == "levels"
            and self.current_level is not None
            and self.current_level.check_complete(self)
        )

    def check_level_failed(self):
        """Called every tick alongside check_level_complete. Delegates to
        the current Level's check_failed hook (see levels.py) - e.g. a timed
        objective's clock running out - so timed fail conditions end the
        round as a loss without any special-casing here."""
        return (
            self.mode == "levels"
            and self.current_level is not None
            and self.current_level.check_failed(self)
        )

    def dev_skip_to_next_level(self):
        """TEMP: dev-only. Unlocks (if needed) the level after the current
        world's highest unlocked level and returns its number, bypassing
        normal completion-based progress. Gated behind constants.DEV_MODE by
        the caller (see main.py's handle_dev_skip_click) - remove alongside
        that flag before release."""
        world_progress = self._world_progress(self.current_world_number)
        highest_unlocked = max(world_progress["unlocked_levels"], default=1)
        next_level = min(highest_unlocked + 1, TOTAL_LEVELS)
        if next_level not in world_progress["unlocked_levels"]:
            world_progress["unlocked_levels"].append(next_level)
            save_progress(self.progress)
        return next_level

    def complete_level(self, current_time):
        """Transition out of a won level: record the score, unlock the next
        level (and the next world, if this was its last level), persist
        progress, and end the round."""
        self.game_active = False
        self._record_high_score()

        world_progress = self._world_progress(self.current_world_number)
        number = self.current_level.number
        if number not in world_progress["completed_levels"]:
            world_progress["completed_levels"].append(number)

        next_number = number + 1
        if next_number <= TOTAL_LEVELS and next_number not in world_progress["unlocked_levels"]:
            world_progress["unlocked_levels"].append(next_number)

        self._maybe_unlock_next_world(world_progress)
        save_progress(self.progress)

        self.game_over_time = current_time

    def _maybe_unlock_next_world(self, world_progress):
        """WORLD EXTENSION POINT: once every level in the current world is
        completed, the next world (if one exists in levels.WORLDS) unlocks
        automatically, with its own Level 1 unlocked to match. Adding a new
        world to WORLDS is all that's needed for it to become reachable."""
        if len(world_progress["completed_levels"]) < TOTAL_LEVELS:
            return
        next_world_number = self.current_world_number + 1
        if next_world_number > len(WORLDS):
            return

        unlocked_worlds = self.progress.setdefault("unlocked_worlds", [1])
        if next_world_number not in unlocked_worlds:
            unlocked_worlds.append(next_world_number)

        next_world_progress = self._world_progress(next_world_number)
        if 1 not in next_world_progress["unlocked_levels"]:
            next_world_progress["unlocked_levels"].append(1)

    def _record_high_score(self):
        """Free Play and each level keep their own high score, since a
        single global figure would be misleading across very different
        difficulties/layouts."""
        if self.mode == "levels" and self.current_level is not None:
            world_progress = self._world_progress(self.current_world_number)
            scores = world_progress["level_high_scores"]
            key = str(self.current_level.number)
            scores[key] = max(scores.get(key, 0), self.score)
        else:
            self.progress["free_play_high_score"] = max(self.progress.get("free_play_high_score", 0), self.score)
        save_progress(self.progress)

    def update(self, time_delta):
        """Update game state"""
        if self.powerup_active:
            self.powerup_timer -= time_delta
            if self.powerup_timer <= 0:
                self.powerup_active = False

        if self.mode == "levels":
            self.level_elapsed_ms += time_delta

    def check_collisions(self):
        """Check for collisions between game objects. O(1) lookups against
        precomputed sets, since obstacles can accumulate without bound over
        a long-running game."""
        head = self.snake.body[0]

        if not (0 <= head[0] < WIDTH and 0 <= head[1] < HEIGHT):
            return False  # Game over: head went off screen
        if head in self.wall_positions:
            return False  # Game over
        if self.snake.collides_with_self():
            return False  # Game over
        if head in self.obstacle_positions:
            return False  # Game over

        if head == self.food.position:
            self.handle_food_collision()

        if self.powerup and head == self.powerup.position:
            self.handle_powerup_collision()

        return True  # Game continues

    def handle_food_collision(self):
        """Handle snake eating food"""
        self.snake.grow()
        self.score += 1
        self.money += 1 * (2 ** self.shop_upgrades["double_money"])

        self.food = Food(self.snake.body, self.wall_positions, self.reachable_positions)

        if self.score % OBSTACLE_SPAWN_SCORE_INTERVAL == 0:
            obstacle = Obstacle(self.snake.body, self.food.position,
                                 self.obstacles,
                                 self.powerup.position if self.powerup else None,
                                 self.wall_positions, self.reachable_positions)
            self.obstacles.append(obstacle)
            self.obstacle_positions.add(obstacle.position)

        if self.score % POWERUP_SPAWN_SCORE_INTERVAL == 0:
            self.powerup = PowerUp(self.snake.body, self.food.position,
                                    self.wall_positions, self.reachable_positions)

    def handle_powerup_collision(self):
        """Handle snake collecting powerup"""
        if self.powerup.type == "speed":
            self.powerup_active = True
            self.powerup_timer = POWERUP_BASE_DURATION_MS + (
                POWERUP_DURATION_INCREMENT_MS * self.shop_upgrades["powerup_duration"]
            )
        self.powerup = None
