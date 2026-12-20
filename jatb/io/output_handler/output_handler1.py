from typing import NamedTuple

from jatb.io.output_handler.Ioutput_handler import IOutputHandler, MAX_GAS_VALUE, MAX_STEER_VALUE
from jatb.trackmania_interface.comm_manager import CommManager

class Action(NamedTuple):
    gas: bool     # full gas or no gas
    steer: float  # -1 full left, 0 straight, 1 full right

ACTIONS: tuple[Action, ...] = (
    Action(gas=True,  steer=0.0),
    Action(gas=True,  steer=-1.0),
    Action(gas=True,  steer=1.0),
    Action(gas=True,  steer=-0.5),
    Action(gas=True,  steer=0.5),
    Action(gas=True,  steer=-0.25),
    Action(gas=True,  steer=0.25),
    Action(gas=False, steer=0.0),
    Action(gas=False, steer=-1.0),
    Action(gas=False, steer=1.0),
)

class OutputHandler1(IOutputHandler):
    """
    action:
        [0] gas
        [1] gas + full left
        [2] gas + full right
        [3] gas + half left
        [4] gas + half right
        [5] gas + quarter left
        [6] gas + quarter right
        [7] nothing (don't press any key)
        [8] full left
        [9] full right
    """

    def get_output_size(self) -> int:
        return len(ACTIONS)

    def send_output_to_the_game(self, action: int, comm_manager: CommManager) -> None:
        gas, steer = ACTIONS[action]
        comm_manager.send_gas(MAX_GAS_VALUE if gas else 0)
        comm_manager.send_steer(int(steer * MAX_STEER_VALUE))