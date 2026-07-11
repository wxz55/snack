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
