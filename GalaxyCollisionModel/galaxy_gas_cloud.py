from dataclasses import dataclass


@dataclass
class GasCloud:
    galaxy: int
    radius: float
    angle: float
    size: float
    color: str
