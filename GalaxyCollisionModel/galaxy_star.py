from dataclasses import dataclass


@dataclass
class Star:
    galaxy: int
    radius: float
    angle: float
    arm_offset: float
    size: float
    color: str
    twinkle: float
    population: str
    x: float = 0.0
    y: float = 0.0
    vx: float = 0.0
    vy: float = 0.0
