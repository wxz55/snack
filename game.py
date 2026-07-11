"""游戏主循环与状态管理"""
import sys
import pygame
from config import (
    WINDOW_WIDTH, WINDOW_HEIGHT,
    GameState, Direction, FoodType, Colors,
    INITIAL_GAME_SPEED, MAX_GAME_SPEED, SPEED_INCREMENT,
    FOODS_PER_SPEEDUP, SLOW_SPEED_PENALTY,
    INITIAL_OBSTACLES, FOODS_PER_OBSTACLE,
    INPUT_TICK_MS,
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


    def _reset_game(self) -> None:
        """重置游戏状态开始新一局"""
        self.snake = Snake()
        self.game_speed = INITIAL_GAME_SPEED
        self.foods_eaten = 0
        self.score_manager.reset()
        self.tick_counter = 0

        # 生成初始障碍物（避开蛇的初始位置）
        blocked = self.snake.positions_set()
        self.obstacles = generate_obstacles(INITIAL_OBSTACLES, blocked)

        # 生成第一个食物
        blocked = self.snake.positions_set() | self.obstacles
        self.food = spawn_food(blocked)

    def _process_input(self, keys) -> None:
        """处理状态特定的键盘输入"""
        if self.state == GameState.MENU:
            self._handle_menu_input(keys)
        elif self.state == GameState.PLAYING:
            self._handle_playing_input(keys)
        elif self.state == GameState.PAUSED:
            self._handle_paused_input(keys)
        elif self.state == GameState.GAME_OVER:
            self._handle_gameover_input(keys)

        # 静音切换（任意状态下生效）
        if keys[pygame.K_m]:
            self.sound_manager.toggle_mute()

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

        # 检查下一步是否会吃到食物
        next_head = (self.snake.head()[0] + self.snake.direction.value[0],
                     self.snake.head()[1] + self.snake.direction.value[1])
        will_eat = (next_head == self.food.position)

        # 单次移动调用
        self.snake.move(food_eaten=will_eat)

        # 碰撞检测（在 move 之后）
        if self.snake.check_wall_collision() or \
           self.snake.check_self_collision() or \
           self.snake.check_obstacle_collision(self.obstacles):
            self._on_death()
            return

        # 处理吃食物
        if will_eat:
            food_eaten = self.food  # 保存引用再生成新食物
            self._on_food_eaten(food_eaten)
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

        self.foods_eaten += 1

        # 速度调整（使用 food.speed_effect 属性）
        if food.speed_effect != 0:
            self.game_speed = max(INITIAL_GAME_SPEED - 2,
                                  self.game_speed + food.speed_effect)

        # 加速
        if self.foods_eaten % FOODS_PER_SPEEDUP == 0 and \
           self.game_speed < MAX_GAME_SPEED:
            self.game_speed += SPEED_INCREMENT

        # 新增障碍物
        if self.foods_eaten % FOODS_PER_OBSTACLE == 0:
            blocked = self.snake.positions_set() | {food.position}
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

            # 始终排空事件队列
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self._quit()

            # 限制键盘输入采样频率
            now = pygame.time.get_ticks()
            if now - self.last_input_tick >= INPUT_TICK_MS:
                self.last_input_tick = now
                keys = pygame.key.get_pressed()
                self._process_input(keys)

            if self.state == GameState.PLAYING:
                game_tick_accumulator += dt
                GAME_TICK_MS = 1000 // self.game_speed
                while game_tick_accumulator >= GAME_TICK_MS:
                    self._update()
                    game_tick_accumulator -= GAME_TICK_MS

            self._render()
