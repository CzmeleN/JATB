from abc import ABC, abstractmethod

class IPolicy(ABC):
    @abstractmethod
    def __init__(self, output_size: int) -> None: ... 
    
    @abstractmethod
    def predict(self, observations: list[float]) -> list[float]: ...

    def for_episode(self) -> "IPolicy":
        return self

    def select_action(self, observations: list[float]) -> int:
        output = self.predict(observations)
        return output.index(max(output))