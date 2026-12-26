from abc import ABC, abstractmethod
from jatb.trackmania_interface import GameState

class IInputHandler(ABC):
    @abstractmethod
    def get_input_size(self) -> int: ...

    @abstractmethod
    def get_input(self, game_state: GameState) -> list[float]: ...

    def get_neutral_inputs(self) -> list[bool]:
        """for every input: True if its connections start with weight 0 in a new population"""
        return [False] * self.get_input_size()
