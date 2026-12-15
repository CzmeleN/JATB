from jatb.game.reward_function import IRewardFunction
from jatb.trackmania_interface import GameState
from jatb.trackmania_interface.game_state import SPEED_MAX


class SpeedProgressRewardFunction(IRewardFunction):
    def __init__(self,
                 speed_weight: float = 1.0,
                 reference_speed: float = 100.0,
                 max_speed_ratio: float = 1.5,
                 lateral_penalty: float = 0.001,
                 finish_bonus: float = 0.5) -> None:
        self._speed_weight = speed_weight
        self._reference_speed = reference_speed
        self._max_speed_ratio = max_speed_ratio
        self._lateral_penalty = lateral_penalty
        self._finish_bonus = finish_bonus

    def compute(self, prev_state: GameState, state: GameState) -> float:
        progress = state.get_progress() - prev_state.get_progress()
        reward = self._scale_by_speed(progress, state) if progress > 0 else progress
        reward -= self._lateral_penalty * self._lateral_ratio(state) ** 2
        if state.get_is_finished() and not prev_state.get_is_finished():
            reward += self._finish_bonus
        return reward

    def _scale_by_speed(self, progress: float, state: GameState) -> float:
        speed_ratio = min(self._forward_speed(state) / self._reference_speed, self._max_speed_ratio)
        return progress * (1.0 + self._speed_weight * speed_ratio)

    @staticmethod
    def _forward_speed(state: GameState) -> float:
        normalized_z = state.get_current_local_speed()[2]
        speed = normalized_z * 2.0 * SPEED_MAX - SPEED_MAX
        return max(speed, 0.0)

    @staticmethod
    def _lateral_ratio(state: GameState) -> float:
        return abs(state.get_centerline_lateral_distance() - 0.5) * 2.0
