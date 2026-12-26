from jatb.io.output_handler.Ioutput_handler import IOutputHandler, MAX_GAS_VALUE, MAX_STEER_VALUE
from jatb.trackmania_interface.comm_manager import CommManager

STEER_OUTPUT: int = 0
GAS_OUTPUT: int = 1
GAS_THRESHOLD: float = 0.5

class OutputHandler2(IOutputHandler):
    """
    continuous outputs, the policy's raw [0, 1] outputs are used directly:
        [0] steer: 0 full left, 0.5 straight, 1 full right
        [1] gas: > 0.5 full gas, otherwise no gas
    """

    is_continuous: bool = True

    def get_output_size(self) -> int:
        return 2

    def send_continuous_output_to_the_game(self, outputs: list[float], comm_manager: CommManager) -> None:
        steer = max(-1.0, min(1.0, 2.0 * outputs[STEER_OUTPUT] - 1.0))
        comm_manager.send_gas(MAX_GAS_VALUE if outputs[GAS_OUTPUT] > GAS_THRESHOLD else 0)
        comm_manager.send_steer(int(steer * MAX_STEER_VALUE))
