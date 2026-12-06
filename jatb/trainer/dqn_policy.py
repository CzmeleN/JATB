import copy
import math
import random

import torch

from jatb.policy import IPolicy
from jatb.trainer.dqn_net import DQN

class DQNGreedyPolicy(IPolicy):
    def __init__(
        self,
        output_size: int,
        net: DQN,
        eps_start: float = 0.9,
        eps_end: float = 0.01,
        eps_decay: float = 2500,
        eps_jitter: float = 0.0,
        device: torch.device | None = None
    ) -> None:
        self.output_size = output_size
        self.net = net
        self.steps_done = 0
        self.eps_start = eps_start
        self.eps_end = eps_end
        self.eps_decay = eps_decay
        self.eps_jitter = eps_jitter
        self.epsilon_scale = 1.0
        self.device = device

    def epsilon(self) -> float:
        scheduled = self.eps_end + (self.eps_start - self.eps_end) * math.exp(-1.0 * self.steps_done / self.eps_decay)
        return min(1.0, scheduled * self.epsilon_scale)

    def for_episode(self) -> "DQNGreedyPolicy":
        episode_policy = copy.copy(self)
        episode_policy.epsilon_scale = math.exp(random.uniform(-self.eps_jitter, self.eps_jitter))
        return episode_policy

    def predict(self, observations: list[float]) -> list[float]:
        with torch.no_grad():
            input = torch.tensor(observations, dtype=torch.float32, device=self.device).unsqueeze(0)
            return self.net(input).squeeze(0).tolist()

    def select_action(self, observations: list[float]) -> int:
        if random.random() < self.epsilon():
            return random.randrange(self.output_size)
        return super().select_action(observations)
