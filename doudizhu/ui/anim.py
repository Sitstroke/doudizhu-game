"""轻量动效：时间轴 + 粒子系统。动效纯视觉，不参与任何规则判定。"""
from __future__ import annotations

import math
import os
import random
import time
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import pygame

from . import draw, theme

Color = Tuple[int, int, int]


def now() -> float:
    return time.monotonic()


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ease_out_back(t: float, overshoot: float = 1.70158) -> float:
    t = max(0.0, min(1.0, t))
    c3 = overshoot + 1
    return 1 + c3 * (t - 1) ** 3 + overshoot * (t - 1) ** 2


class Timeline:
    """命名计时器。"""

    def __init__(self) -> None:
        self.muted = os.environ.get("DOUDIZHU_NO_ANIM") == "1"
        self._starts: Dict[str, float] = {}

    def trigger(self, name: str, at: Optional[float] = None) -> None:
        self._starts[name] = now() if at is None else at

    def progress(self, name: str, duration: float, at: Optional[float] = None) -> float:
        if self.muted:
            return 1.0
        start = self._starts.get(name)
        if start is None:
            return 1.0
        current = now() if at is None else at
        return max(0.0, min(1.0, (current - start) / max(duration, 1e-6)))

    def active(self, name: str, duration: float) -> bool:
        return self.progress(name, duration) < 1.0


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    size: int
    color: Color
    shape: str  # rect / circle / ♠♥♣♦
    rot: float
    vrot: float
    gravity: float


class ParticleSystem:
    def __init__(self, limit: int = 160) -> None:
        self.limit = limit
        self.items: List[Particle] = []
        self._rng = random.Random(2024)

    def clear(self) -> None:
        self.items.clear()

    def burst(
        self,
        x: float,
        y: float,
        count: int = 26,
        colors: Optional[Sequence[Color]] = None,
        speed: Tuple[float, float] = (90, 320),
        gravity: float = 620.0,
        shapes: Sequence[str] = ("rect", "circle", "♠", "♥", "♣", "♦"),
        size: Tuple[int, int] = (5, 10),
        life: Tuple[float, float] = (0.5, 1.1),
        angle: Tuple[float, float] = (0.0, 360.0),
    ) -> None:
        colors = colors or (theme.GOLD, theme.GOLD_BRIGHT, theme.GOLD_DARK, theme.CARD_RED)
        for _ in range(count):
            if len(self.items) >= self.limit:
                break
            radians = math.radians(self._rng.uniform(*angle))
            velocity = self._rng.uniform(*speed)
            duration = self._rng.uniform(*life)
            self.items.append(
                Particle(
                    x=x + self._rng.uniform(-8, 8),
                    y=y + self._rng.uniform(-8, 8),
                    vx=math.cos(radians) * velocity,
                    vy=math.sin(radians) * velocity,
                    life=duration,
                    max_life=duration,
                    size=self._rng.randint(*size),
                    color=self._rng.choice(list(colors)),
                    shape=self._rng.choice(list(shapes)),
                    rot=self._rng.uniform(0, 360),
                    vrot=self._rng.uniform(-320, 320),
                    gravity=gravity,
                )
            )

    def confetti(self, width: int, count: int = 70) -> None:
        """从天而降的彩带/花色。"""
        colors = (theme.GOLD, theme.GOLD_BRIGHT, theme.CARD_RED, theme.SUCCESS, theme.IVORY)
        shapes = ("rect", "rect", "♠", "♥", "♣", "♦")
        for _ in range(count):
            if len(self.items) >= self.limit:
                break
            duration = self._rng.uniform(1.8, 2.8)
            self.items.append(
                Particle(
                    x=self._rng.uniform(0, width),
                    y=self._rng.uniform(-40, -5),
                    vx=self._rng.uniform(-50, 50),
                    vy=self._rng.uniform(80, 200),
                    life=duration,
                    max_life=duration,
                    size=self._rng.randint(6, 11),
                    color=self._rng.choice(colors),
                    shape=self._rng.choice(shapes),
                    rot=self._rng.uniform(0, 360),
                    vrot=self._rng.uniform(-260, 260),
                    gravity=90.0,
                )
            )

    def update(self, dt: float) -> None:
        if not self.items:
            return
        alive: List[Particle] = []
        for particle in self.items:
            particle.life -= dt
            if particle.life <= 0:
                continue
            particle.vy += particle.gravity * dt
            particle.x += particle.vx * dt
            particle.y += particle.vy * dt
            particle.rot += particle.vrot * dt
            alive.append(particle)
        self.items = alive

    def draw(self, surface: pygame.Surface) -> None:
        for particle in self.items:
            fade = min(1.0, particle.life / 0.35)
            alpha = int(255 * fade)
            if particle.shape in ("rect", "circle"):
                size = particle.size
                chip = pygame.Surface((size, size), pygame.SRCALPHA)
                if particle.shape == "rect":
                    chip.fill((*particle.color, 255))
                else:
                    pygame.draw.circle(chip, (*particle.color, 255), (size // 2, size // 2), size // 2)
                chip = pygame.transform.rotate(chip, particle.rot)
                chip.set_alpha(alpha)
                surface.blit(chip, chip.get_rect(center=(int(particle.x), int(particle.y))))
            else:
                suit = draw.suit_surface(particle.shape, particle.size * 2, particle.color).copy()
                suit = pygame.transform.rotate(suit, particle.rot)
                suit.set_alpha(alpha)
                surface.blit(suit, suit.get_rect(center=(int(particle.x), int(particle.y))))
