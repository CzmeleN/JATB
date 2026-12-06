from jatb.io.output_handler.Ioutput_handler import IOutputHandler
from jatb.trackmania_interface.comm_manager import CommManager

MAX_GAS_VALUE: int = 65536
MAX_RIGHT_VALUE: int = 65536
MAX_LEFT_VALUE: int = -65536

class OutputHandler0(IOutputHandler):
    """ 
    action: 
        [0] gas - binary value
        [1] left 
        [2] right 
        [3] gas + left 
        [4] gas + right 
        [5] nothing (don't press any key)
    """
    
    def get_output_size(self) -> int:
        return 6
     
    def send_output_to_the_game(self, action: int, comm_manager: CommManager) -> None:
        match action:
            case 0:
                self.__send_gas(comm_manager)
                comm_manager.send_steer(0)
            case 1:
                comm_manager.send_gas(0)
                self.__send_left(comm_manager)
            case 2:
                comm_manager.send_gas(0)
                self.__send_right(comm_manager)
            case 3:
                self.__send_gas(comm_manager)
                self.__send_left(comm_manager)
            case 4:
                self.__send_gas(comm_manager)
                self.__send_right(comm_manager)
            case 5:
                comm_manager.send_gas(0)
                comm_manager.send_steer(0)

    @staticmethod
    def __send_gas(comm_manager: CommManager) -> None:
        comm_manager.send_gas(MAX_GAS_VALUE)

    @staticmethod
    def __send_left(comm_manager: CommManager) -> None:
        comm_manager.send_steer(MAX_LEFT_VALUE)

    @staticmethod
    def __send_right(comm_manager: CommManager) -> None:
        comm_manager.send_steer(MAX_RIGHT_VALUE)
