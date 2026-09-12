# snake.py
from collections import deque
from constants import CELL_SIZE

OPPOSITE_DIRECTIONS = {"UP": "DOWN", "DOWN": "UP", "LEFT": "RIGHT", "RIGHT": "LEFT"}


class Snake:
    def __init__(self):
        start_x = 5 * CELL_SIZE
        start_y = 5 * CELL_SIZE
        initial_body = [
            (start_x, start_y),
            (start_x - CELL_SIZE, start_y),
            (start_x - 2 * CELL_SIZE, start_y),
        ]
        self.body = deque(initial_body)
        # Snapshot of positions before the last move, used by the renderer to
        # interpolate smooth motion between grid ticks instead of snapping.
        self.prev_body = list(initial_body)
        self.direction = "RIGHT"

    def move(self):
        """Advance one grid cell in the current direction (deque: O(1) head/tail ops)."""
        self.prev_body = list(self.body)

        x, y = self.body[0]
        if self.direction == "UP":
            y -= CELL_SIZE
        elif self.direction == "DOWN":
            y += CELL_SIZE
        elif self.direction == "LEFT":
            x -= CELL_SIZE
        elif self.direction == "RIGHT":
            x += CELL_SIZE

        self.body.appendleft((x, y))
        self.body.pop()

    def grow(self):
        """Keep the tail segment in place for one extra tick, extending the snake."""
        self.body.append(self.body[-1])

    def set_direction(self, new_direction):
        if new_direction != OPPOSITE_DIRECTIONS.get(self.direction):
            self.direction = new_direction

    def collides_with_self(self):
        """True if the head occupies the same cell as any other body segment."""
        head = self.body[0]
        return any(head == segment for segment in list(self.body)[1:])
