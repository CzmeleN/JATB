from jatb.game.reward_function import IRewardFunction
from jatb.trackmania_interface import GameState

class CenterlineProgressRewardFunction(IRewardFunction):
    def __init__(self, lateral_penalty: float = 0.0005) -> None:
        self._lateral_penalty = lateral_penalty

    def compute(self, prev_state: GameState, state: GameState) -> float:
        progress = state.get_progress() - prev_state.get_progress()
        lateral = abs(state.get_centerline_lateral_distance() - 0.5) * 2.0
        return progress - self._lateral_penalty * lateral ** 2
