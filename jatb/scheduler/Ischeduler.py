from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence
from jatb.policy import IPolicy
from .results import GameResult, Transition


class IScheduler(ABC):
    @abstractmethod
    def run_games(self, policies: Sequence[IPolicy]) -> Sequence[GameResult]: ...
        # TODO should return output in the same order as input

    @abstractmethod
    def collect_steps(
        self,
        make_policy: Callable[[], IPolicy],
        num_steps: int,
    ) -> list[Transition]: ...
        # make_policy is called once per episode
    
    @abstractmethod
    def get_input_size(self) -> int: ... 
    
    @abstractmethod
    def get_output_size(self) -> int: ...

    @abstractmethod
    def get_neutral_inputs(self) -> list[bool]: ...
