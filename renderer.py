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
