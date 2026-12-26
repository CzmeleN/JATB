import math

from jatb.config import MAX_RACE_TIME_MS
from jatb.game.reward_function import IRewardFunction
from jatb.trackmania_interface import GameState
from jatb.trackmania_interface.game_state import SPEED_MAX

LINE_WEIGHT: float = 0.8
LINE_SIGMA_M: float = 8.0
SPEED_WEIGHT: float = 2.0
REFERENCE_SPEED: float = 100.0
SPEED_EXPONENT: float = 2.0
FINISH_BONUS_M: float = 2000.0
TIME_BONUS_PER_S: float = 4000.0
WALL_CONTACT_PENALTY_PER_TICK: float = 0.0

class SpeedProgressRewardFunction(IRewardFunction):
    def compute(self, prev_state: GameState, state: GameState) -> float:
        distance = state.get_track_distance_m() - prev_state.get_track_distance_m()
        line_loss = 0.0
        if distance > 0:
            full_reward = distance * self._speed_factor(state)
            reward = full_reward * self._line_factor(state)
            line_loss = full_reward - reward
        else:
            reward = distance
        state.set_line_penalty(prev_state.get_line_penalty() + line_loss)

        if state.get_is_finished() and not prev_state.get_is_finished():
            reward += FINISH_BONUS_M + self._time_bonus(state) + state.get_line_penalty()

        wall_contacts = state.get_wall_contacts() - prev_state.get_wall_contacts()
        reward -= WALL_CONTACT_PENALTY_PER_TICK * wall_contacts

        return reward

    def _line_factor(self, state: GameState) -> float:
        closeness = math.exp(-(state.get_centerline_lateral_distance_m() / LINE_SIGMA_M) ** 2)
        return 1.0 - LINE_WEIGHT + LINE_WEIGHT * closeness

    def _speed_factor(self, state: GameState) -> float:
        speed_ratio = (self._forward_speed(state) / REFERENCE_SPEED) ** SPEED_EXPONENT
        return 1.0 + SPEED_WEIGHT * speed_ratio

    def _time_bonus(self, state: GameState) -> float:
        seconds_left = max(0.0, (MAX_RACE_TIME_MS - state.get_race_time_ms()) / 1000)
        return TIME_BONUS_PER_S * seconds_left

    @staticmethod
    def _forward_speed(state: GameState) -> float:
        normalized_z = state.get_current_local_speed()[2]
        speed = normalized_z * 2.0 * SPEED_MAX - SPEED_MAX
        return max(speed, 0.0)
