from jatb.game.reward_function import IRewardFunction
from jatb.trackmania_interface import GameState
from jatb.trackmania_interface.game_state import SPEED_MAX


class SpeedProgressRewardFunction(IRewardFunction):
    def __init__(self,
                 max_lateral_distance_m: float = 16.0,
                 speed_weight: float = 1.0,
                 reference_speed: float = 100.0,
                 max_speed_ratio: float = 1.5,
                 finish_bonus_m: float = 500.0) -> None:
        self._max_lateral_distance_m = max_lateral_distance_m
        self._speed_weight = speed_weight
        self._reference_speed = reference_speed
        self._max_speed_ratio = max_speed_ratio
        self._finish_bonus_m = finish_bonus_m

    def compute(self, prev_state: GameState, state: GameState) -> float:
        distance = state.get_track_distance_m() - prev_state.get_track_distance_m()
        if distance > 0:
            reward = distance * self._closeness(state) * self._speed_factor(state)
        else:
            reward = distance
        if state.get_is_finished() and not prev_state.get_is_finished():
            reward += self._finish_bonus_m
        return reward

    def _closeness(self, state: GameState) -> float:
        ratio = abs(state.get_centerline_lateral_distance_m()) / self._max_lateral_distance_m
        return max(0.0, 1.0 - ratio ** 2)

    def _speed_factor(self, state: GameState) -> float:
        speed_ratio = min(self._forward_speed(state) / self._reference_speed, self._max_speed_ratio)
        return 1.0 + self._speed_weight * speed_ratio

    @staticmethod
    def _forward_speed(state: GameState) -> float:
        normalized_z = state.get_current_local_speed()[2]
        speed = normalized_z * 2.0 * SPEED_MAX - SPEED_MAX
        return max(speed, 0.0)
