from abc import ABC, abstractmethod
from jatb.trackmania_interface.comm_manager import CommManager

MAX_GAS_VALUE: int = 65536
MAX_STEER_VALUE: int = 65536

class IOutputHandler(ABC):
    @abstractmethod
    def get_output_size(self) -> int: ...

    @abstractmethod 
    def send_output_to_the_game(self, action: int, comm_manager: CommManager) -> None: ...