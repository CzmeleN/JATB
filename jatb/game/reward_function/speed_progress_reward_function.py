import math
from jatb.game.reward_function import IRewardFunction
from jatb.trackmania_interface import GameState

class SpeedProgressRewardFunction(IRewardFunction):
    def __init__(self,
                 line_weight: float = 0.5,
                 line_sigma_m: float = 8.0,
                 finish_bonus_m: float = 2000.0,
                 time_bonus_per_s: float = 2000.0,
                 time_limit_ms: int = 45_000) -> None:
        self._line_weight = line_weight
        self._line_sigma_m = line_sigma_m
        self._finish_bonus_m = finish_bonus_m
        self._time_bonus_per_s = time_bonus_per_s
        self._time_limit_ms = time_limit_ms

    def compute(self, prev_state: GameState, state: GameState) -> float:
        distance = state.get_track_distance_m() - prev_state.get_track_distance_m()
        reward = distance * self._line_factor(state) if distance > 0 else distance
        if state.get_is_finished() and not prev_state.get_is_finished():
            reward += self._finish_bonus_m + self._time_bonus(state)
        return reward

    def _line_factor(self, state: GameState) -> float:
        closeness = math.exp(-(state.get_centerline_lateral_distance_m() / self._line_sigma_m) ** 2)
        return 1.0 - self._line_weight + self._line_weight * closeness

    def _time_bonus(self, state: GameState) -> float:
        seconds_left = max(0.0, (self._time_limit_ms - state.get_race_time_ms()) / 1000)
        return self._time_bonus_per_s * seconds_left