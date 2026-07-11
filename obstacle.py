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
