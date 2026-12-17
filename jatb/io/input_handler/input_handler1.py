from jatb.io.input_handler.input_handler0 import InputHandler0
from jatb.trackmania_interface import GameState

class InputHandler1(InputHandler0):
    """
    input:
        * all InputHandler0 inputs (18 inputs)
        * distance to next checkpoint
    """

    def get_input(self, game_state: GameState) -> list[float]:
        input: list[float] = super().get_input(game_state)
        input.append(game_state.get_distance_to_next_checkpoint())
        return input

    def get_input_size(self) -> int:
        return super().get_input_size() + 1