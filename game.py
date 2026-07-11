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
