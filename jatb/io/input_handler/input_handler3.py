from jatb.io.input_handler.input_handler2 import InputHandler2
from jatb.trackmania_interface import GameState
from jatb.trackmania_interface.game_state import LOOKAHEAD_DISTANCES_I3_M

class InputHandler3(InputHandler2):
    """
    input:
        * all InputHandler2 inputs (20 inputs)
        * angle to the centerline point ahead for every distance in LOOKAHEAD_DISTANCES_M (3 inputs)
    """

    def get_input(self, game_state: GameState) -> list[float]:
        input: list[float] = super().get_input(game_state)
        input.extend(game_state.get_lookahead_angles(LOOKAHEAD_DISTANCES_I3_M))
        return input

    def get_input_size(self) -> int:
        return super().get_input_size() + len(LOOKAHEAD_DISTANCES_I3_M)
