class Shop:
    def __init__(self, game_state):
        self.game_state = game_state
        self.upgrade_costs = {
            "speed_boost": lambda level: 10 * (level + 1),
            "starting_length": lambda level: 15 * (level + 1),
            "powerup_duration": lambda level: 20 * (level + 1),
            "double_money": lambda level: 50 * (2 ** level)
        }
        self.upgrade_names = {
            "speed_boost": "Speed Boost",
            "starting_length": "Starting Length",
            "powerup_duration": "Power-up Duration",
            "double_money": "Double Money"
        }

    def get_upgrade_cost(self, upgrade_type):
        """Get the cost for the next level of an upgrade"""
        current_level = self.game_state.shop_upgrades[upgrade_type]
        return self.upgrade_costs[upgrade_type](current_level)

    def can_afford_upgrade(self, upgrade_type):
        """Check if player can afford the upgrade"""
        return self.game_state.money >= self.get_upgrade_cost(upgrade_type)

    def purchase_upgrade(self, upgrade_type):
        """Attempt to purchase an upgrade"""
        cost = self.get_upgrade_cost(upgrade_type)
        if self.game_state.money >= cost:
            self.game_state.money -= cost
            self.game_state.shop_upgrades[upgrade_type] += 1
            return True
        return False

    def get_upgrade_description(self, upgrade_type):
        """Get the description for an upgrade"""
        level = self.game_state.shop_upgrades[upgrade_type]
        cost = self.get_upgrade_cost(upgrade_type)
        
        descriptions = {
            "speed_boost": f"Speed Boost (Level {level})\nMake your snake move faster\nCost: {cost} coins",
            "starting_length": f"Starting Length (Level {level})\nStart with a longer snake\nCost: {cost} coins",
            "powerup_duration": f"Power-up Duration (Level {level})\nMake power-ups last longer\nCost: {cost} coins",
            "double_money": f"Double Money (Level {level})\nMultiply money earned by {2**level}x\nCost: {cost} coins"
        }
        
        return descriptions[upgrade_type]