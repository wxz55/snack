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
