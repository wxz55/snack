"""蛇的数据结构、移动、碰撞检测"""
from collections import deque
from config import CELL_SIZE, GRID_WIDTH, GRID_HEIGHT, Direction


class Snake:
    def __init__(self):
        center_x = GRID_WIDTH // 2
        center_y = GRID_HEIGHT // 2
        # 初始 3 节，水平排列，头朝右
        self._body: deque[tuple[int, int]] = deque([
            (center_x, center_y),
            (center_x - 1, center_y),
            (center_x - 2, center_y),
        ])
        self._direction = Direction.RIGHT
        self._next_direction = Direction.RIGHT
        self._grow_pending = False

    @property
    def direction(self) -> Direction:
        return self._direction

    def set_direction(self, new_dir: Direction) -> None:
        """设置方向，禁止 180 度反向"""
        if new_dir != self._direction.opposite():
            self._next_direction = new_dir

    def head(self) -> tuple[int, int]:
        return self._body[0]

    def body(self) -> deque[tuple[int, int]]:
        return self._body

    def positions_set(self) -> set[tuple[int, int]]:
        """返回蛇占据的所有格子集合，用于碰撞检测"""
        return set(self._body)

    def move(self, food_eaten: bool = False) -> None:
        """移动蛇一格。food_eaten=True 时尾部不删除，实现成长。"""
        self._direction = self._next_direction
        dx, dy = self._direction.value
        hx, hy = self._body[0]
        new_head = (hx + dx, hy + dy)
        self._body.appendleft(new_head)
        if food_eaten:
            self._grow_pending = True
        if self._grow_pending:
            self._grow_pending = False
        else:
            self._body.pop()

    def check_wall_collision(self) -> bool:
        """检查蛇头是否撞墙"""
        hx, hy = self._body[0]
        return hx < 0 or hx >= GRID_WIDTH or hy < 0 or hy >= GRID_HEIGHT

    def check_self_collision(self) -> bool:
        """检查蛇头是否撞到自己身体"""
        return self._body[0] in list(self._body)[1:]

    def check_obstacle_collision(self, obstacles: set[tuple[int, int]]) -> bool:
        """检查蛇头是否撞到障碍物"""
        return self._body[0] in obstacles

    @property
    def length(self) -> int:
        return len(self._body)
