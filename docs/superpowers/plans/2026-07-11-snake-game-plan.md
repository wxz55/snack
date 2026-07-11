# 贪吃蛇游戏 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 用 Python + Pygame 实现完整版贪吃蛇游戏（多种食物、障碍物、音效、最高分记录、现代简约视觉风格）

**Architecture:** 9 个独立模块，从底层常量到上层游戏循环逐层构建。每个模块有单一职责，通过明确定义的接口通信。

**Tech Stack:** Python 3, Pygame 2.x

## Global Constraints

- 窗口分辨率 800×600，网格单元 20px（40×30 网格）
- 游戏 tick 初始 10 FPS，每吃 5 个食物 +1，上限 25 FPS
- 三种食物：普通(70%/10分)、加分(15%/30分/金色光晕)、减速(15%/5分/-2FPS)
- 初始 5 个障碍物，每 10 食物 +1，上限 15 个
- 蛇身渐变色 #00d2ff → #3a7bd5，背景 #1a1a2e
- 最高分持久化到 highscore.json
- 音效纯程序化生成，无外部文件依赖

---

### Task 1: 配置文件 (config.py)

**Files:**
- Create: `config.py`

**Interfaces:**
- Produces: `CELL_SIZE`, `GRID_WIDTH`, `GRID_HEIGHT`, `WINDOW_WIDTH`, `WINDOW_HEIGHT`, `FPS`, `COLORS`, `GameState` enum, `Direction` enum, `FoodType` enum, 各种速度/概率常量

`config.py` 是所有模块的共同依赖，必须先完成。

- [ ] **Step 1: 创建 config.py**

```python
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
```

- [ ] **Step 2: 验证 config.py 无语法错误**

Run: `python -c "import config; print('OK')"`
Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add config.py
git commit -m "feat: add game config constants"
```

---

### Task 2: 蛇模块 (snake.py)

**Files:**
- Create: `snake.py`

**Interfaces:**
- Consumes: `config.CELL_SIZE`, `config.GRID_WIDTH`, `config.GRID_HEIGHT`, `config.Direction`
- Produces: `Snake` class — `__init__()`, `move(food_eaten: bool) -> None`, `head() -> tuple[int, int]`, `body() -> deque`, `check_self_collision() -> bool`, `check_wall_collision() -> bool`, `check_obstacle_collision(obstacles: set) -> bool`, `set_direction(d: Direction) -> None`, `positions_set() -> set`

- [ ] **Step 1: 创建 snake.py**

```python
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
```

- [ ] **Step 2: 验证模块可导入**

Run: `python -c "from snake import Snake; s = Snake(); print('head:', s.head(), 'len:', s.length)"`
Expected: `head: (20, 15) len: 3`

- [ ] **Step 3: Commit**

```bash
git add snake.py
git commit -m "feat: add Snake class with movement and collision"
```

---

### Task 3: 食物模块 (food.py)

**Files:**
- Create: `food.py`

**Interfaces:**
- Consumes: `config.FoodType`, `config.GRID_WIDTH`, `config.GRID_HEIGHT`, `config.FOOD_NORMAL_PROB`, `config.FOOD_BONUS_PROB`, `config.FOOD_SLOW_PROB`, `config.SCORE_NORMAL`, `config.SCORE_BONUS`, `config.SCORE_SLOW`
- Produces: `Food` dataclass — `position: tuple[int, int]`, `type: FoodType`, `score: int`; `spawn_food(snake_positions: set, obstacle_positions: set) -> Food`

- [ ] **Step 1: 创建 food.py**

```python
"""食物生成与类型管理"""
import random
from dataclasses import dataclass
from config import (
    FoodType, GRID_WIDTH, GRID_HEIGHT,
    FOOD_NORMAL_PROB, FOOD_BONUS_PROB, FOOD_SLOW_PROB,
    SCORE_NORMAL, SCORE_BONUS, SCORE_SLOW,
)


@dataclass
class Food:
    position: tuple[int, int]
    type: FoodType

    @property
    def score(self) -> int:
        scores = {
            FoodType.NORMAL: SCORE_NORMAL,
            FoodType.BONUS: SCORE_BONUS,
            FoodType.SLOW: SCORE_SLOW,
        }
        return scores[self.type]

    @property
    def speed_effect(self) -> int:
        """返回对游戏速度的影响值，0 表示无影响"""
        if self.type == FoodType.SLOW:
            return -2  # 具体值在 game.py 中处理
        return 0


def _random_food_type() -> FoodType:
    """按概率加权随机选择食物类型"""
    roll = random.random()
    if roll < FOOD_NORMAL_PROB:
        return FoodType.NORMAL
    elif roll < FOOD_NORMAL_PROB + FOOD_BONUS_PROB:
        return FoodType.BONUS
    else:
        return FoodType.SLOW


def spawn_food(
    blocked: set[tuple[int, int]]
) -> Food:
    """在未被占用的格子中随机生成食物。blocked 包含蛇身、障碍物等所有不可用位置。"""
    available = [
        (x, y)
        for x in range(GRID_WIDTH)
        for y in range(GRID_HEIGHT)
        if (x, y) not in blocked
    ]
    if not available:
        # 极端情况：地图被填满（几乎不会发生），回退到第一个格子
        position = (0, 0)
    else:
        position = random.choice(available)
    return Food(position=position, type=_random_food_type())
```

- [ ] **Step 2: 验证模块可导入并测试生成逻辑**

Run: `python -c "from food import spawn_food; f = spawn_food(set()); print('pos:', f.position, 'type:', f.type, 'score:', f.score)"`
Expected: 随机位置和类型，无报错

- [ ] **Step 3: Commit**

```bash
git add food.py
git commit -m "feat: add food spawning with weighted types"
```

---

### Task 4: 障碍物模块 (obstacle.py)

**Files:**
- Create: `obstacle.py`

**Interfaces:**
- Consumes: `config.GRID_WIDTH`, `config.GRID_HEIGHT`, `config.INITIAL_OBSTACLES`, `config.MAX_OBSTACLES`, `config.FOODS_PER_OBSTACLE`, `config.OBSTACLE_MIN_SIZE`, `config.OBSTACLE_MAX_SIZE`
- Produces: `generate_obstacles(count: int, blocked: set) -> set[tuple[int, int]]`; `add_one_obstacle(existing: set, blocked: set) -> set[tuple[int, int]]`

- [ ] **Step 1: 创建 obstacle.py**

```python
"""障碍物生成与管理"""
import random
from config import (
    GRID_WIDTH, GRID_HEIGHT, INITIAL_OBSTACLES, MAX_OBSTACLES,
    FOODS_PER_OBSTACLE, OBSTACLE_MIN_SIZE, OBSTACLE_MAX_SIZE,
)


def _try_place_segment(
    blocked: set[tuple[int, int]],
    existing: set[tuple[int, int]],
) -> tuple[int, int] | None:
    """尝试放置一个障碍物格子。返回位置或 None（无可用位置时）。"""
    available = [
        (x, y)
        for x in range(GRID_WIDTH)
        for y in range(GRID_HEIGHT)
        if (x, y) not in blocked and (x, y) not in existing
    ]
    if not available:
        return None
    return random.choice(available)


def _generate_segment(
    blocked: set[tuple[int, int]],
    existing: set[tuple[int, int]],
) -> set[tuple[int, int]]:
    """生成一段连续的障碍物（1-3 格水平或垂直相连）"""
    size = random.randint(OBSTACLE_MIN_SIZE, OBSTACLE_MAX_SIZE)
    start = _try_place_segment(blocked, existing)
    if start is None:
        return set()
    segment = {start}
    # 随机方向：水平或垂直
    direction = random.choice([(1, 0), (0, 1)])
    x, y = start
    for _ in range(size - 1):
        x += direction[0]
        y += direction[1]
        if 0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT:
            pos = (x, y)
            if pos not in blocked and pos not in existing:
                segment.add(pos)
            else:
                break  # 被挡住了，停止延伸
    return segment


def generate_obstacles(
    count: int, blocked: set[tuple[int, int]]
) -> set[tuple[int, int]]:
    """生成指定数量的障碍物段。blocked 为不可放置的位置集合。"""
    obstacles: set[tuple[int, int]] = set()
    for _ in range(count):
        if len(obstacles) >= MAX_OBSTACLES * OBSTACLE_MAX_SIZE:
            break
        segment = _generate_segment(blocked, obstacles)
        obstacles.update(segment)
    return obstacles


def add_one_obstacle(
    existing: set[tuple[int, int]], blocked: set[tuple[int, int]]
) -> set[tuple[int, int]]:
    """在已有障碍物基础上新增一段，返回更新后的集合。"""
    if len(existing) >= MAX_OBSTACLES * OBSTACLE_MAX_SIZE:
        return existing
    segment = _generate_segment(blocked, existing)
    return existing | segment
```

- [ ] **Step 2: 验证模块可导入并测试生成**

Run: `python -c "from obstacle import generate_obstacles; obs = generate_obstacles(5, set()); print('obstacle cells:', len(obs), 'sample:', list(obs)[:3])"`
Expected: 生成 5-15 个障碍物格子，无报错

- [ ] **Step 3: Commit**

```bash
git add obstacle.py
git commit -m "feat: add obstacle generation"
```

---

### Task 5: 分数管理模块 (score_manager.py)

**Files:**
- Create: `score_manager.py`

**Interfaces:**
- Consumes: `config.HIGHSCORE_FILE`
- Produces: `ScoreManager` class — `__init__()`, `score: int`, `high_score: int`, `add_score(points: int) -> bool` (返回是否破纪录), `is_new_highscore: bool`, `reset()`, `save()`, `load()`

- [ ] **Step 1: 创建 score_manager.py**

```python
"""分数与最高分管理"""
import json
import os
from config import HIGHSCORE_FILE


class ScoreManager:
    def __init__(self):
        self.score: int = 0
        self.high_score: int = 0
        self.is_new_highscore: bool = False
        self._load()

    def _load(self) -> None:
        """从 JSON 文件加载最高分"""
        if os.path.exists(HIGHSCORE_FILE):
            try:
                with open(HIGHSCORE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.high_score = data.get("high_score", 0)
            except (json.JSONDecodeError, KeyError):
                self.high_score = 0

    def save(self) -> None:
        """保存最高分到 JSON 文件"""
        if self.score > self.high_score:
            self.high_score = self.score
        with open(HIGHSCORE_FILE, "w", encoding="utf-8") as f:
            json.dump({"high_score": self.high_score}, f)

    def add_score(self, points: int) -> bool:
        """加分，返回是否首次打破最高分。"""
        self.score += points
        if self.score > self.high_score and not self.is_new_highscore:
            self.is_new_highscore = True
            return True
        return False

    def reset(self) -> None:
        """重置当前分数，保留最高分"""
        self.score = 0
        self.is_new_highscore = False
```

- [ ] **Step 2: 验证模块可导入并测试基本逻辑**

Run: `python -c "from score_manager import ScoreManager; sm = ScoreManager(); sm.add_score(100); print('score:', sm.score, 'high:', sm.high_score)"`
Expected: `score: 100 high: 0`（首次运行无文件）

- [ ] **Step 3: Commit**

```bash
git add score_manager.py
git commit -m "feat: add score manager with high score persistence"
```

---

### Task 6: 音效管理模块 (sound_manager.py)

**Files:**
- Create: `sound_manager.py`

**Interfaces:**
- Consumes: `pygame.mixer`
- Produces: `SoundManager` class — `__init__()`, `play_eat()`, `play_death()`, `play_select()`, `toggle_mute()`, `muted: bool`, `cleanup()`

- [ ] **Step 1: 创建 sound_manager.py**

```python
"""程序化音效管理（无需外部音频文件）"""
import math
import struct
import pygame


def _generate_sine_wave(frequency: float, duration: float,
                        volume: float = 0.3, sample_rate: int = 22050) -> pygame.mixer.Sound:
    """生成正弦波音效"""
    num_samples = int(sample_rate * duration)
    samples = []
    for i in range(num_samples):
        t = i / sample_rate
        # 带衰减包络
        envelope = max(0, 1.0 - t / duration)
        value = int(32767 * volume * envelope * math.sin(2 * math.pi * frequency * t))
        samples.append(value)
    raw_data = struct.pack(f"<{num_samples}h", *samples)
    return pygame.mixer.Sound(buffer=raw_data)


def _generate_noise(duration: float, volume: float = 0.2,
                    sample_rate: int = 22050) -> pygame.mixer.Sound:
    """生成白噪声音效（用于死亡音效）"""
    import random
    num_samples = int(sample_rate * duration)
    samples = []
    for i in range(num_samples):
        t = i / sample_rate
        envelope = max(0, 1.0 - t / duration)
        value = int(32767 * volume * envelope * (random.random() * 2 - 1))
        samples.append(value)
    raw_data = struct.pack(f"<{num_samples}h", *samples)
    return pygame.mixer.Sound(buffer=raw_data)


def _generate_chord(frequencies: list[float], duration: float,
                    volume: float = 0.2, sample_rate: int = 22050) -> pygame.mixer.Sound:
    """生成和弦音效（多个频率叠加）"""
    num_samples = int(sample_rate * duration)
    samples = []
    for i in range(num_samples):
        t = i / sample_rate
        envelope = max(0, 1.0 - t / duration)
        value = 0
        for freq in frequencies:
            value += math.sin(2 * math.pi * freq * t)
        value = int(32767 * volume * envelope * value / len(frequencies))
        samples.append(value)
    raw_data = struct.pack(f"<{num_samples}h", *samples)
    return pygame.mixer.Sound(buffer=raw_data)


class SoundManager:
    def __init__(self):
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=22050, size=-16, channels=1)
        self._eat_sound = _generate_chord([880, 1320], 0.08, volume=0.25)
        self._bonus_sound = _generate_chord([660, 880, 1100, 1320], 0.15, volume=0.3)
        self._slow_sound = _generate_sine_wave(220, 0.12, volume=0.2)
        self._death_sound = _generate_noise(0.3, volume=0.3)
        self._select_sound = _generate_sine_wave(440, 0.06, volume=0.15)
        self._muted = False

    @property
    def muted(self) -> bool:
        return self._muted

    def play_eat(self, is_bonus: bool = False, is_slow: bool = False) -> None:
        if self._muted:
            return
        if is_bonus:
            self._bonus_sound.play()
        elif is_slow:
            self._slow_sound.play()
        else:
            self._eat_sound.play()

    def play_death(self) -> None:
        if not self._muted:
            self._death_sound.play()

    def play_select(self) -> None:
        if not self._muted:
            self._select_sound.play()

    def toggle_mute(self) -> None:
        self._muted = not self._muted

    def cleanup(self) -> None:
        pygame.mixer.quit()
```

- [ ] **Step 2: 验证模块可导入（需 pygame 环境）**

Run: `python -c "import pygame; from sound_manager import SoundManager; print('SoundManager ready')"`
Expected: `SoundManager ready`（无报错）

- [ ] **Step 3: Commit**

```bash
git add sound_manager.py
git commit -m "feat: add procedural sound effects manager"
```

---

### Task 7: 渲染模块 (renderer.py)

**Files:**
- Create: `renderer.py`

**Interfaces:**
- Consumes: `pygame`, `config.Colors`, `config.CELL_SIZE`, `config.GRID_WIDTH`, `config.GRID_HEIGHT`, `config.WINDOW_WIDTH`, `config.WINDOW_HEIGHT`, `config.GameState`, `config.FoodType`, `config.Direction`; `snake.Snake`, `food.Food`, `score_manager.ScoreManager`
- Produces: `Renderer` class — `__init__(screen)`, `draw_grid()`, `draw_snake(snake, tick)`, `draw_food(food, tick)`, `draw_obstacles(obstacles)`, `draw_hud(score_manager)`, `draw_menu(score_manager)`, `draw_pause_overlay()`, `draw_game_over(score_manager)`, `particle_burst(pos, food_type)`, `update_particles()`

- [ ] **Step 1: 创建 renderer.py**

```python
"""渲染模块 — 绘制游戏所有视觉元素"""
import math
import random
import pygame
from config import (
    Colors, CELL_SIZE, GRID_WIDTH, GRID_HEIGHT,
    WINDOW_WIDTH, WINDOW_HEIGHT, GameState, FoodType, Direction,
)


def _lerp_color(c1: tuple[int, int, int], c2: tuple[int, int, int],
                t: float) -> tuple[int, int, int]:
    """线性插值两个颜色"""
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


class Particle:
    """单个粒子"""
    def __init__(self, x: float, y: float, color: tuple[int, int, int]):
        self.x = x
        self.y = y
        self.color = color
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(1.5, 4.0)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.life = 1.0  # 1.0 → 0.0
        self.decay = random.uniform(0.02, 0.05)
        self.size = random.randint(2, 5)

    def update(self) -> bool:
        """返回 True 表示粒子还活着"""
        self.x += self.vx
        self.y += self.vy
        self.life -= self.decay
        return self.life > 0

    def draw(self, screen: pygame.Surface) -> None:
        alpha = int(255 * self.life)
        radius = max(1, int(self.size * self.life))
        # 在临时 surface 上绘制以支持 alpha
        surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        color_with_alpha = (*self.color, alpha)
        pygame.draw.circle(surf, color_with_alpha, (radius, radius), radius)
        screen.blit(surf, (self.x - radius, self.y - radius))


class Renderer:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self._font_large = pygame.font.Font(None, 72)
        self._font_medium = pygame.font.Font(None, 48)
        self._font_small = pygame.font.Font(None, 28)
        self._font_hud = pygame.font.Font(None, 24)
        self._particles: list[Particle] = []

    # === 网格 ===
    def draw_grid(self) -> None:
        """绘制隐约可见的网格线"""
        for x in range(0, WINDOW_WIDTH, CELL_SIZE):
            pygame.draw.line(
                self.screen, Colors.GRID_LINE,
                (x, 0), (x, WINDOW_HEIGHT), 1
            )
        for y in range(0, WINDOW_HEIGHT, CELL_SIZE):
            pygame.draw.line(
                self.screen, Colors.GRID_LINE,
                (0, y), (WINDOW_WIDTH, y), 1
            )

    # === 蛇 ===
    def draw_snake(self, snake, tick: int) -> None:
        """绘制圆角蛇身，头部渐变色 + 眼睛"""
        body = snake.body()
        total = len(body)
        for i, (gx, gy) in enumerate(body):
            px = gx * CELL_SIZE
            py = gy * CELL_SIZE

            # 渐变色：头部亮 → 尾部暗
            t = i / max(total - 1, 1)
            color = _lerp_color(Colors.SNAKE_HEAD, Colors.SNAKE_TAIL, t)

            # 圆角矩形
            margin = 1
            rect = pygame.Rect(px + margin, py + margin,
                             CELL_SIZE - margin * 2, CELL_SIZE - margin * 2)
            radius = 6 if i == 0 else 4
            pygame.draw.rect(self.screen, color, rect, border_radius=radius)

        # 蛇头眼睛
        self._draw_eyes(snake)

    def _draw_eyes(self, snake) -> None:
        """在蛇头上绘制眼睛"""
        hx, hy = snake.head()
        px = hx * CELL_SIZE
        py = hy * CELL_SIZE
        direction = snake.direction
        center_x = px + CELL_SIZE // 2
        center_y = py + CELL_SIZE // 2

        # 根据方向计算眼睛偏移
        if direction == Direction.RIGHT:
            offsets = [(4, -3), (4, 3)]
        elif direction == Direction.LEFT:
            offsets = [(-4, -3), (-4, 3)]
        elif direction == Direction.UP:
            offsets = [(-3, -4), (3, -4)]
        else:  # DOWN
            offsets = [(-3, 4), (3, 4)]

        for ox, oy in offsets:
            eye_x = center_x + ox
            eye_y = center_y + oy
            # 白色眼球
            pygame.draw.circle(self.screen, Colors.SNAKE_EYE_WHITE, (eye_x, eye_y), 4)
            # 黑色瞳孔（偏向移动方向）
            pupil_x = eye_x + ox * 0.3
            pupil_y = eye_y + oy * 0.3
            pygame.draw.circle(self.screen, Colors.SNAKE_EYE_PUPIL,
                             (int(pupil_x), int(pupil_y)), 2)

    # === 食物 ===
    def draw_food(self, food, tick: int) -> None:
        """绘制食物，加分食物有光晕动画"""
        if food is None:
            return
        gx, gy = food.position
        px = gx * CELL_SIZE + CELL_SIZE // 2
        py = gy * CELL_SIZE + CELL_SIZE // 2

        if food.type == FoodType.BONUS:
            # 光晕动画：正弦波缩放
            glow_radius = int(CELL_SIZE // 2 + 4 + 3 * math.sin(tick * 0.15))
            glow_alpha = int(80 + 40 * math.sin(tick * 0.2))
            glow_surf = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (*Colors.FOOD_BONUS, glow_alpha),
                             (glow_radius, glow_radius), glow_radius)
            self.screen.blit(glow_surf, (px - glow_radius, py - glow_radius))

        color_map = {
            FoodType.NORMAL: Colors.FOOD_NORMAL,
            FoodType.BONUS: Colors.FOOD_BONUS,
            FoodType.SLOW: Colors.FOOD_SLOW,
        }
        color = color_map.get(food.type, Colors.FOOD_NORMAL)
        pygame.draw.circle(self.screen, color, (px, py), CELL_SIZE // 2 - 2)

    # === 障碍物 ===
    def draw_obstacles(self, obstacles: set[tuple[int, int]]) -> None:
        """绘制障碍物为灰色圆角方块"""
        for gx, gy in obstacles:
            px = gx * CELL_SIZE + 2
            py = gy * CELL_SIZE + 2
            rect = pygame.Rect(px, py, CELL_SIZE - 4, CELL_SIZE - 4)
            pygame.draw.rect(self.screen, Colors.OBSTACLE, rect, border_radius=3)

    # === HUD（顶部信息栏） ===
    def draw_hud(self, score_manager) -> None:
        """绘制顶部分数和最高分"""
        # 半透明背景条
        hud_rect = pygame.Rect(0, 0, WINDOW_WIDTH, 32)
        hud_surf = pygame.Surface((WINDOW_WIDTH, 32), pygame.SRCALPHA)
        hud_surf.fill((0, 0, 0, 120))
        self.screen.blit(hud_surf, (0, 0))

        score_text = self._font_hud.render(
            f"SCORE: {score_manager.score}", True, Colors.TEXT_PRIMARY
        )
        high_text = self._font_hud.render(
            f"HIGH: {score_manager.high_score}", True, Colors.TEXT_SECONDARY
        )
        self.screen.blit(score_text, (12, 6))
        self.screen.blit(high_text, (WINDOW_WIDTH - high_text.get_width() - 12, 6))

        if score_manager.is_new_highscore:
            new_text = self._font_hud.render(
                "★ NEW HIGH SCORE!", True, Colors.TEXT_ACCENT
            )
            cx = WINDOW_WIDTH // 2 - new_text.get_width() // 2
            self.screen.blit(new_text, (cx, 6))

    # === 菜单画面 ===
    def draw_menu(self, score_manager) -> None:
        """绘制开始菜单"""
        # 标题
        title = self._font_large.render("SNAKE", True, Colors.TEXT_ACCENT)
        tx = WINDOW_WIDTH // 2 - title.get_width() // 2
        ty = WINDOW_HEIGHT // 2 - 120
        self.screen.blit(title, (tx, ty))

        # 最高分
        high_text = self._font_small.render(
            f"High Score: {score_manager.high_score}", True, Colors.TEXT_SECONDARY
        )
        hx = WINDOW_WIDTH // 2 - high_text.get_width() // 2
        self.screen.blit(high_text, (hx, ty + 90))

        # 提示文字（闪烁）
        if pygame.time.get_ticks() % 1000 < 700:
            hint = self._font_small.render(
                "Press SPACE to Start", True, Colors.TEXT_PRIMARY
            )
            hx = WINDOW_WIDTH // 2 - hint.get_width() // 2
            self.screen.blit(hint, (hx, WINDOW_HEIGHT // 2 + 60))

        # 操作说明
        controls = self._font_hud.render(
            "Controls: Arrow Keys/WASD to move | P to pause | M to mute",
            True, Colors.TEXT_SECONDARY
        )
        cx = WINDOW_WIDTH // 2 - controls.get_width() // 2
        self.screen.blit(controls, (cx, WINDOW_HEIGHT - 50))

    # === 暂停覆盖层 ===
    def draw_pause_overlay(self) -> None:
        """绘制半透明暂停覆盖层"""
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.screen.blit(overlay, (0, 0))

        paused_text = self._font_medium.render("PAUSED", True, Colors.TEXT_PRIMARY)
        px = WINDOW_WIDTH // 2 - paused_text.get_width() // 2
        py = WINDOW_HEIGHT // 2 - paused_text.get_height() // 2
        self.screen.blit(paused_text, (px, py))

        hint = self._font_small.render("Press P to Resume", True, Colors.TEXT_SECONDARY)
        hx = WINDOW_WIDTH // 2 - hint.get_width() // 2
        self.screen.blit(hint, (hx, py + 60))

    # === 结束画面 ===
    def draw_game_over(self, score_manager) -> None:
        """绘制游戏结束画面"""
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.screen.blit(overlay, (0, 0))

        go_text = self._font_large.render("GAME OVER", True, Colors.FOOD_NORMAL)
        gx = WINDOW_WIDTH // 2 - go_text.get_width() // 2
        gy = WINDOW_HEIGHT // 2 - 100
        self.screen.blit(go_text, (gx, gy))

        score_text = self._font_medium.render(
            f"Score: {score_manager.score}", True, Colors.TEXT_PRIMARY
        )
        sx = WINDOW_WIDTH // 2 - score_text.get_width() // 2
        self.screen.blit(score_text, (sx, gy + 70))

        if score_manager.is_new_highscore:
            new_text = self._font_small.render(
                "★ NEW HIGH SCORE! ★", True, Colors.TEXT_ACCENT
            )
            nx = WINDOW_WIDTH // 2 - new_text.get_width() // 2
            self.screen.blit(new_text, (nx, gy + 120))

        # 闪烁提示
        if pygame.time.get_ticks() % 1000 < 700:
            hint = self._font_small.render(
                "Press SPACE to Restart", True, Colors.TEXT_PRIMARY
            )
            hx = WINDOW_WIDTH // 2 - hint.get_width() // 2
            self.screen.blit(hint, (hx, WINDOW_HEIGHT // 2 + 80))

    # === 粒子系统 ===
    def particle_burst(self, grid_pos: tuple[int, int], food_type: FoodType) -> None:
        """在指定网格位置产生粒子爆发"""
        px = grid_pos[0] * CELL_SIZE + CELL_SIZE // 2
        py = grid_pos[1] * CELL_SIZE + CELL_SIZE // 2
        color_map = {
            FoodType.NORMAL: Colors.FOOD_NORMAL,
            FoodType.BONUS: Colors.FOOD_BONUS,
            FoodType.SLOW: Colors.FOOD_SLOW,
        }
        color = color_map.get(food_type, Colors.PARTICLE)
        count = 15 if food_type == FoodType.BONUS else 8
        for _ in range(count):
            self._particles.append(Particle(px, py, color))

    def update_particles(self) -> None:
        """更新所有粒子状态，移除已死亡的"""
        self._particles = [p for p in self._particles if p.update()]

    def draw_particles(self) -> None:
        """绘制所有活跃粒子"""
        for p in self._particles:
            p.draw(self.screen)
```

- [ ] **Step 2: 验证模块可导入**

Run: `python -c "import pygame; from renderer import Renderer; print('Renderer ready')"`
Expected: `Renderer ready`

- [ ] **Step 3: Commit**

```bash
git add renderer.py
git commit -m "feat: add renderer with snake, food, particles, overlays"
```

---

### Task 8: 游戏核心 (game.py)

**Files:**
- Create: `game.py`

**Interfaces:**
- Consumes: 所有之前创建的模块
- Produces: `Game` class — `__init__()`, `run()`

- [ ] **Step 1: 创建 game.py**

```python
"""游戏主循环与状态管理"""
import sys
import pygame
from config import (
    WINDOW_WIDTH, WINDOW_HEIGHT, CELL_SIZE, GRID_WIDTH, GRID_HEIGHT,
    GameState, Direction, FoodType, Colors,
    INITIAL_GAME_SPEED, MAX_GAME_SPEED, SPEED_INCREMENT,
    FOODS_PER_SPEEDUP, SLOW_SPEED_PENALTY,
    INITIAL_OBSTACLES, MAX_OBSTACLES, FOODS_PER_OBSTACLE,
)
from snake import Snake
from food import spawn_food
from obstacle import generate_obstacles, add_one_obstacle
from renderer import Renderer
from score_manager import ScoreManager
from sound_manager import SoundManager


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Snake")
        self.clock = pygame.time.Clock()

        self.renderer = Renderer(self.screen)
        self.score_manager = ScoreManager()
        self.sound_manager = SoundManager()

        self.state = GameState.MENU
        self.snake: Snake = None
        self.food = None
        self.obstacles: set[tuple[int, int]] = set()
        self.game_speed = INITIAL_GAME_SPEED
        self.foods_eaten = 0
        self.last_input_tick = 0
        self.tick_counter = 0  # 用于动画

        self._direction_queue: list[Direction] = []  # 方向输入队列

    def _reset_game(self) -> None:
        """重置游戏状态开始新一局"""
        self.snake = Snake()
        self.game_speed = INITIAL_GAME_SPEED
        self.foods_eaten = 0
        self.score_manager.reset()
        self._direction_queue.clear()

        # 生成初始障碍物（避开蛇的初始位置）
        blocked = self.snake.positions_set()
        self.obstacles = generate_obstacles(INITIAL_OBSTACLES, blocked)

        # 生成第一个食物
        blocked = self.snake.positions_set() | self.obstacles
        self.food = spawn_food(blocked)

    def _handle_input(self) -> None:
        """处理全局输入（在任意状态都生效的按键）"""
        now = pygame.time.get_ticks()
        keys = pygame.key.get_pressed()

        # 输入采样间隔
        if now - self.last_input_tick < 120:
            return
        self.last_input_tick = now

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._quit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_m:
                    self.sound_manager.toggle_mute()
                    self.renderer._particles.clear()

        if self.state == GameState.MENU:
            self._handle_menu_input(keys)
        elif self.state == GameState.PLAYING:
            self._handle_playing_input(keys)
        elif self.state == GameState.PAUSED:
            self._handle_paused_input(keys)
        elif self.state == GameState.GAME_OVER:
            self._handle_gameover_input(keys)

    def _handle_menu_input(self, keys) -> None:
        if keys[pygame.K_SPACE]:
            self.sound_manager.play_select()
            self._reset_game()
            self.state = GameState.PLAYING

    def _handle_playing_input(self, keys) -> None:
        # 方向输入（支持方向键和 WASD）
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.snake.set_direction(Direction.UP)
        elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.snake.set_direction(Direction.DOWN)
        elif keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.snake.set_direction(Direction.LEFT)
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.snake.set_direction(Direction.RIGHT)
        elif keys[pygame.K_p] or keys[pygame.K_ESCAPE]:
            self.state = GameState.PAUSED

    def _handle_paused_input(self, keys) -> None:
        if keys[pygame.K_p] or keys[pygame.K_ESCAPE]:
            self.state = GameState.PLAYING

    def _handle_gameover_input(self, keys) -> None:
        if keys[pygame.K_SPACE]:
            self.sound_manager.play_select()
            self._reset_game()
            self.state = GameState.PLAYING

    def _update(self) -> None:
        """游戏逻辑更新（每游戏 tick 调用一次）"""
        if self.state != GameState.PLAYING:
            return

        self.tick_counter += 1

        # 蛇移动
        self.snake.move()

        # 碰撞检测
        if self.snake.check_wall_collision() or \
           self.snake.check_self_collision() or \
           self.snake.check_obstacle_collision(self.obstacles):
            self._on_death()
            return

        # 吃食物检测
        if self.snake.head() == self.food.position:
            food = self.food
            self._on_food_eaten(food)
            # 生成新食物
            blocked = self.snake.positions_set() | self.obstacles
            self.food = spawn_food(blocked)

        # 更新粒子
        self.renderer.update_particles()

    def _on_food_eaten(self, food) -> None:
        """处理吃食物事件"""
        # 音效
        is_bonus = food.type == FoodType.BONUS
        is_slow = food.type == FoodType.SLOW
        self.sound_manager.play_eat(is_bonus=is_bonus, is_slow=is_slow)

        # 分数
        self.score_manager.add_score(food.score)

        # 粒子
        self.renderer.particle_burst(food.position, food.type)

        # 蛇成长
        self.snake.move(food_eaten=True)

        self.foods_eaten += 1

        # 速度调整
        if is_slow and self.game_speed > INITIAL_GAME_SPEED:
            self.game_speed = max(INITIAL_GAME_SPEED,
                                  self.game_speed - SLOW_SPEED_PENALTY)

        # 加速
        if self.foods_eaten % FOODS_PER_SPEEDUP == 0 and \
           self.game_speed < MAX_GAME_SPEED:
            self.game_speed += SPEED_INCREMENT

        # 新增障碍物
        if self.foods_eaten % FOODS_PER_OBSTACLE == 0:
            blocked = self.snake.positions_set() | {self.food.position}
            self.obstacles = add_one_obstacle(self.obstacles, blocked)

    def _on_death(self) -> None:
        """处理死亡事件"""
        self.sound_manager.play_death()
        self.score_manager.save()
        self.state = GameState.GAME_OVER

    def _render(self) -> None:
        """渲染当前帧"""
        self.screen.fill(Colors.BACKGROUND)
        self.renderer.draw_grid()

        if self.state == GameState.MENU:
            self.renderer.draw_menu(self.score_manager)
        else:
            # PLAYING / PAUSED / GAME_OVER 都需要绘制游戏画面
            if self.obstacles:
                self.renderer.draw_obstacles(self.obstacles)
            if self.food:
                self.renderer.draw_food(self.food, self.tick_counter)
            if self.snake:
                self.renderer.draw_snake(self.snake, self.tick_counter)
            self.renderer.draw_hud(self.score_manager)
            self.renderer.draw_particles()

            if self.state == GameState.PAUSED:
                self.renderer.draw_pause_overlay()
            elif self.state == GameState.GAME_OVER:
                self.renderer.draw_game_over(self.score_manager)

        pygame.display.flip()

    def _quit(self) -> None:
        """安全退出"""
        self.score_manager.save()
        self.sound_manager.cleanup()
        pygame.quit()
        sys.exit()

    def run(self) -> None:
        """主游戏循环"""
        # 固定渲染帧率 60 FPS，游戏逻辑按 game_speed 运行
        game_tick_accumulator = 0
        GAME_TICK_MS = 1000 // self.game_speed

        while True:
            dt = self.clock.tick(60)  # 60 FPS 渲染
            self._handle_input()

            if self.state == GameState.PLAYING:
                game_tick_accumulator += dt
                GAME_TICK_MS = 1000 // self.game_speed
                while game_tick_accumulator >= GAME_TICK_MS:
                    self._update()
                    game_tick_accumulator -= GAME_TICK_MS

            self._render()
```

- [ ] **Step 2: 验证模块可导入**

Run: `python -c "import pygame; from game import Game; print('Game class ready')"`
Expected: `Game class ready`

- [ ] **Step 3: Commit**

```bash
git add game.py
git commit -m "feat: add game core with state machine and main loop"
```

---

### Task 9: 入口文件 (main.py)

**Files:**
- Create: `main.py`

**Interfaces:**
- Consumes: `game.Game`
- Produces: 可执行入口

- [ ] **Step 1: 创建 main.py**

```python
"""贪吃蛇游戏入口"""
from game import Game


def main():
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 最终验证 — 确认所有模块能正常导入**

Run: `python -c "from game import Game; print('All modules loaded successfully')"`
Expected: `All modules loaded successfully`

- [ ] **Step 3: 运行游戏确认窗口能打开**

Run: `python main.py`（手动关闭窗口确认无报错）

- [ ] **Step 4: Commit**

```bash
git add main.py
git commit -m "feat: add main entry point"
```

---

## 验证清单

完成所有 Task 后，手动验证以下功能：

1. `python main.py` — 游戏窗口正常打开，显示菜单
2. 按空格开始游戏，蛇从中央向右移动
3. 方向键/WASD 能控制方向，不能 180 度反向
4. 吃到食物得分增加，蛇变长，有粒子特效
5. 加分食物（金色）有光晕动画，分数 +30
6. 减速食物（绿色）吃到后速度降低
7. 撞墙/自身/障碍物 → 游戏结束画面
8. 按 P 暂停，再按恢复
9. 按 M 静音/恢复
10. 游戏结束按空格重新开始
11. 最高分持久化到 highscore.json
12. 打破最高分时显示 "NEW HIGH SCORE!"
