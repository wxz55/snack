"""食物生成与类型管理"""
import random
from dataclasses import dataclass
from config import (
    FoodType, GRID_WIDTH, GRID_HEIGHT,
    FOOD_NORMAL_PROB, FOOD_BONUS_PROB, FOOD_SLOW_PROB,
    SCORE_NORMAL, SCORE_BONUS, SCORE_SLOW,
    SLOW_SPEED_PENALTY,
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
            return -SLOW_SPEED_PENALTY  # 具体值在 game.py 中处理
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
