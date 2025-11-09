from snake import Snake
from food import Food
from powerup import PowerUp
from obstacle import Obstacle
from wall import generate_random_walls

class GameState:
    def __init__(self):
        self.reset_game()
        self.money = 0
        self.high_score = 0
        self.game_active = False
        self.in_shop = False
        self.shop_upgrades = {
            "speed_boost": 0,      # Number of speed upgrades purchased
            "starting_length": 0,   # Number of starting length upgrades
            "powerup_duration": 0,  # Number of power-up duration upgrades
            "double_money": 0      # Double money multiplier level
        }
        
    def get_current_speed(self):
        """Get the current speed of the snake based on powerups and upgrades"""
        base_speed = 8  # Base speed from constants
        speed_boost = self.shop_upgrades["speed_boost"] * 2  # Each upgrade adds 2 to speed
        speed = base_speed + speed_boost
        if self.powerup_active:  # If speed powerup is active
            speed *= 1.5  # 50% speed boost
        return speed

    def reset_game(self):
        """Reset the game state for a new game"""
        self.snake = Snake()
        self.walls = generate_random_walls(self.snake.body, None, None, [])
        wall_positions = []
        for wall in self.walls:
            wall_positions.extend(wall.positions)
        self.food = Food(self.snake.body, wall_positions)
        self.obstacles = []
        self.powerup = None
        self.powerup_active = False
        self.powerup_timer = 0
        self.score = 0

    def update(self, time_delta):
        """Update game state"""
        # Update powerup timer
        if self.powerup_active:
            self.powerup_timer -= time_delta
            if self.powerup_timer <= 0:
                self.powerup_active = False

    def check_collisions(self):
        """Check for collisions between game objects"""
        head = self.snake.body[0]
        
        # Check wall collisions
        for wall in self.walls:
            if head in wall.positions:
                return False  # Game over
        
        # Check self collision
        if head in self.snake.body[1:]:
            return False  # Game over
            
        # Check obstacle collisions
        for obstacle in self.obstacles:
            if head == obstacle.position:
                return False  # Game over

        # Check food collision
        if head == self.food.position:
            self.handle_food_collision()

        # Check powerup collision
        if self.powerup and head == self.powerup.position:
            self.handle_powerup_collision()

        return True  # Game continues

    def handle_food_collision(self):
        """Handle snake eating food"""
        self.snake.grow()
        self.score += 1
        self.money += 1 * (2 ** self.shop_upgrades["double_money"])
        
        # Get all occupied positions
        wall_positions = []
        for wall in self.walls:
            wall_positions.extend(wall.positions)
        
        # Spawn new food
        self.food = Food(self.snake.body, wall_positions)
        
        # Occasionally spawn obstacles or powerups
        if self.score % 5 == 0:  # Every 5 points
            self.obstacles.append(Obstacle(self.snake.body, self.food.position,
                                        self.obstacles, 
                                        self.powerup.position if self.powerup else None,
                                        wall_positions))
        if self.score % 10 == 0:  # Every 10 points
            self.powerup = PowerUp(self.snake.body, self.food.position, wall_positions)

    def handle_powerup_collision(self):
        """Handle snake collecting powerup"""
        if self.powerup.type == "speed":
            self.powerup_active = True
            base_duration = 5000  # 5 seconds
            duration_increase = 1000 * self.shop_upgrades["powerup_duration"]  # +1 second per upgrade
            self.powerup_timer = base_duration + duration_increase
        self.powerup = None