import math

from jatb.game.reward_function import IRewardFunction
from jatb.trackmania_interface import GameState
from jatb.trackmania_interface.game_state import SPEED_MAX


class SpeedProgressRewardFunction(IRewardFunction):
    def __init__(self,
                 line_sigma_m: float = 6.0,
                 speed_weight: float = 2.0,
                 reference_speed: float = 100.0,
                 speed_exponent: float = 2.0,
                 finish_bonus_m: float = 5000.0,
                 time_bonus_m_per_s: float = 500.0,
                 time_limit_ms: int = 45_000) -> None:
        self._line_sigma_m = line_sigma_m
        self._speed_weight = speed_weight
        self._reference_speed = reference_speed
        self._speed_exponent = speed_exponent
        self._finish_bonus_m = finish_bonus_m
        self._time_bonus_m_per_s = time_bonus_m_per_s
        self._time_limit_ms = time_limit_ms

    def compute(self, prev_state: GameState, state: GameState) -> float:
        distance = state.get_track_distance_m() - prev_state.get_track_distance_m()
        if distance > 0:
            reward = distance * self._closeness(state) * self._speed_factor(state)
        else:
            reward = distance
        if state.get_is_finished() and not prev_state.get_is_finished():
            reward += self._finish_bonus_m + self._time_bonus(state)
        return reward

    def _closeness(self, state: GameState) -> float:
        ratio = state.get_centerline_lateral_distance_m() / self._line_sigma_m
        return math.exp(-ratio ** 2)

    def _speed_factor(self, state: GameState) -> float:
        speed_ratio = (self._forward_speed(state) / self._reference_speed) ** self._speed_exponent
        return 1.0 + self._speed_weight * speed_ratio

    def _time_bonus(self, state: GameState) -> float:
        seconds_left = max(0.0, (self._time_limit_ms - state.get_race_time_ms()) / 1000)
        return self._time_bonus_m_per_s * seconds_left

    @staticmethod
    def _forward_speed(state: GameState) -> float:
        normalized_z = state.get_current_local_speed()[2]
        speed = normalized_z * 2.0 * SPEED_MAX - SPEED_MAX
        return max(speed, 0.0)
