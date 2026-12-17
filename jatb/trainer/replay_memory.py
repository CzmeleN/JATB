from jatb.scheduler import Transition
from collections import deque
from pathlib import Path
import random

import torch

class ReplayMemory(object):

    def __init__(self, capacity):
        self.memory = deque([], maxlen=capacity)

    def push(self, *args):
        """Save a transition"""
        self.memory.append(Transition(*args))

    def extend(self, transitions):
        """Save many transitions, once maxlen is reached the oldest ones drop out (like in push)"""
        self.memory.extend(transitions)

    def sample(self, batch_size):
        return random.sample(self.memory, batch_size)

    def save(self, path: Path) -> None:
        tmp_path = path.with_suffix(".tmp")
        torch.save({
            "state": torch.tensor([t.state for t in self.memory], dtype=torch.float32),
            "action": torch.tensor([t.action for t in self.memory], dtype=torch.long),
            "reward": torch.tensor([t.reward for t in self.memory], dtype=torch.float64),
            "next_state": torch.tensor([t.next_state for t in self.memory], dtype=torch.float32),
            "finished": torch.tensor([t.finished for t in self.memory], dtype=torch.bool),
            "done": torch.tensor([t.done for t in self.memory], dtype=torch.bool),
        }, tmp_path)
        tmp_path.replace(path)

    def load(self, path: Path) -> None:
        data = torch.load(path)
        self.memory.clear()
        self.memory.extend(Transition(*fields) for fields in zip(
            data["state"].tolist(), data["action"].tolist(), data["reward"].tolist(),
            data["next_state"].tolist(), data["finished"].tolist(), data["done"].tolist()))

    def __len__(self):
        return len(self.memory)
