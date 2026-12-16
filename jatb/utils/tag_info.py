from dataclasses import dataclass
from enum import Enum

MAX_DISTANCE = 1850.0

class Side(Enum):
    NONE = 0
    LEFT = 1
    RIGHT = 2

@dataclass(frozen=True, slots=True)
class TagInfo:
    race_time: int
    tag: str
    side: Side
    distance: float
