from jatb.io.input_handler.input_handler1 import InputHandler1
from jatb.trackmania_interface import GameState

class InputHandler2(InputHandler1):
    """
    input:
        * all InputHandler1 inputs (19 inputs)
        * progress along the track
    """

    def get_input(self, game_state: GameState) -> list[float]:
        input: list[float] = super().get_input(game_state)
        input.append(game_state.get_progress())
        return input

    def get_input_size(self) -> int:
        return super().get_input_size() + 1