import math

from jatb.io.input_handler.input_handler4 import InputHandler4
from jatb.trackmania_interface import GameState

PROGRESS_WINDOWS: int = 30
PROGRESS_WINDOW_WIDTH: float = 0.6 / (PROGRESS_WINDOWS - 1)

class InputHandler6(InputHandler4):
    """
    input:
        * all InputHandler4 inputs (27 inputs)
        * PROGRESS_WINDOWS narrow gaussian windows over the progress along the track (30 inputs)
    """

    def get_input(self, game_state: GameState) -> list[float]:
        input: list[float] = super().get_input(game_state)
        progress = game_state.get_progress()
        for k in range(PROGRESS_WINDOWS):
            center = k / (PROGRESS_WINDOWS - 1)
            input.append(math.exp(-((progress - center) / PROGRESS_WINDOW_WIDTH) ** 2))
        return input

    def get_input_size(self) -> int:
        return super().get_input_size() + PROGRESS_WINDOWS

    def get_neutral_inputs(self) -> list[bool]:
        return [False] * super().get_input_size() + [True] * PROGRESS_WINDOWS
