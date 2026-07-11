"""游戏常量配置"""
from enum import Enum, auto


# === 窗口与网格 ===
CELL_SIZE = 20
GRID_WIDTH = 40
GRID_HEIGHT = 30
WINDOW_WIDTH = CELL_SIZE * GRID_WIDTH   # 800
WINDOW_HEIGHT = CELL_SIZE * GRID_HEIGHT  # 600

# === 游戏速度 ===
INITIAL_GAME_SPEED = 10     # 初始 FPS（游戏逻辑 tick）
MAX_GAME_SPEED = 25         # 最大 FPS
SPEED_INCREMENT = 1         # 每次加速增加的量
FOODS_PER_SPEEDUP = 5       # 每吃 N 个食物加速一次
INPUT_TICK_MS = 120         # 输入采样间隔

# === 障碍物 ===
INITIAL_OBSTACLES = 5
MAX_OBSTACLES = 15
FOODS_PER_OBSTACLE = 10     # 每吃 N 个食物增加一个障碍物
OBSTACLE_MIN_SIZE = 1
OBSTACLE_MAX_SIZE = 3

# === 食物概率 ===
FOOD_NORMAL_PROB = 0.70
FOOD_BONUS_PROB = 0.15
FOOD_SLOW_PROB = 0.15

# === 得分 ===
SCORE_NORMAL = 10
SCORE_BONUS = 30
SCORE_SLOW = 5
SLOW_SPEED_PENALTY = 2      # 吃减速食物降低的 FPS

# === 高分文件 ===
HIGHSCORE_FILE = "highscore.json"

# === 颜色 ===
class Colors:
    BACKGROUND = (26, 26, 46)        # #1a1a2e
    GRID_LINE = (40, 40, 60)         # 隐约网格线
    SNAKE_HEAD = (0, 210, 255)       # #00d2ff
    SNAKE_TAIL = (58, 123, 213)      # #3a7bd5
    SNAKE_EYE_WHITE = (255, 255, 255)
    SNAKE_EYE_PUPIL = (20, 20, 30)
    FOOD_NORMAL = (255, 70, 70)      # 红色
    FOOD_BONUS = (255, 215, 0)       # 金色
    FOOD_SLOW = (100, 255, 100)      # 绿色
    OBSTACLE = (80, 80, 100)         # 灰色
    TEXT_PRIMARY = (230, 230, 240)
    TEXT_SECONDARY = (150, 150, 170)
    TEXT_ACCENT = (0, 210, 255)      # 青色强调
    OVERLAY = (0, 0, 0, 160)         # 半透明覆盖层
    PARTICLE = (255, 200, 50)        # 粒子颜色


# === 游戏状态 ===
class GameState(Enum):
    MENU = auto()
    PLAYING = auto()
    PAUSED = auto()
    GAME_OVER = auto()


# === 方向 ===
class Direction(Enum):
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

    def opposite(self):
        opposites = {
            Direction.UP: Direction.DOWN,
            Direction.DOWN: Direction.UP,
            Direction.LEFT: Direction.RIGHT,
            Direction.RIGHT: Direction.LEFT,
        }
        return opposites[self]


# === 食物类型 ===
class FoodType(Enum):
    NORMAL = auto()
    BONUS = auto()
    SLOW = auto()
