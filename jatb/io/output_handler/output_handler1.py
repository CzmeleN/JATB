from jatb.io.output_handler.Ioutput_handler import IOutputHandler
from jatb.trackmania_interface.comm_manager import CommManager

MAX_GAS_VALUE: int = 65536
MAX_RIGHT_VALUE: int = 65536
MAX_LEFT_VALUE: int = -65536

class OutputHandler1(IOutputHandler):
    """
    gas is always pressed, the policy only steers
    (fewer actions, so random exploration still drives forward)
    action:
        [0] gas
        [1] gas + left
        [2] gas + right
    """

    def get_output_size(self) -> int:
        return 3

    def send_output_to_the_game(self, action: int, comm_manager: CommManager) -> None:
        comm_manager.send_gas(MAX_GAS_VALUE)
        match action:
            case 0:
                comm_manager.send_steer(0)
            case 1:
                comm_manager.send_steer(MAX_LEFT_VALUE)
            case 2:
                comm_manager.send_steer(MAX_RIGHT_VALUE)
            case _:
                raise ValueError(f"unknown action {action}")
