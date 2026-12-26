from jatb.io.input_handler.input_handler3 import InputHandler3
from jatb.trackmania_interface import GameState
from jatb.trackmania_interface.game_state import LOOKAHEAD_DISTANCES_I4_M

class InputHandler4(InputHandler3):
    """
    input:
        * all InputHandler3 inputs (23 inputs)
        * angle to the centerline point ahead for every distance in LOOKAHEAD_DISTANCES_I4_M (2 inputs)
        * last steer sent to the game: -1 full left, 0 straight, 1 full right
        * last gas sent to the game: 0 no gas, 1 full gas
    """

    def get_input(self, game_state: GameState) -> list[float]:
        input: list[float] = super().get_input(game_state)
        input.extend(game_state.get_lookahead_angles(LOOKAHEAD_DISTANCES_I4_M))
        input.append(game_state.get_last_steer())
        input.append(game_state.get_last_gas())
        return input

    def get_input_size(self) -> int:
        return super().get_input_size() + len(LOOKAHEAD_DISTANCES_I4_M) + 2
