from abc import ABC, abstractmethod
from jatb.trackmania_interface.comm_manager import CommManager

MAX_GAS_VALUE: int = 65536
MAX_STEER_VALUE: int = 65536

class IOutputHandler(ABC):
    is_continuous: bool = False

    @abstractmethod
    def get_output_size(self) -> int: ...

    def send_output_to_the_game(self, action: int, comm_manager: CommManager) -> None:
        raise NotImplementedError(f"{type(self).__name__} doesn't take argmax actions")

    def send_continuous_output_to_the_game(self, outputs: list[float], comm_manager: CommManager) -> None:
        raise NotImplementedError(f"{type(self).__name__} doesn't take continuous outputs")
