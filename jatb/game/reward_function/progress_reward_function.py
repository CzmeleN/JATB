from jatb.game.reward_function import IRewardFunction
from jatb.trackmania_interface import MapDataProvider
from jatb.trackmania_interface import GameState

class ProgressRewardFunction(IRewardFunction):
    def compute(self, prev_state: GameState, state: GameState) -> float:
        return state.get_progress() - prev_state.get_progress()
