import torch
import torch.nn as nn
import torch.optim as optim

from jatb.scheduler import Transition
from jatb.trainer.dqn_config import DQNConfig
from jatb.trainer.dqn_net import DQN
from jatb.trainer.dqn_policy import DQNGreedyPolicy

class DQNAgent:
    def __init__(
        self,
        n_observations: int,
        n_actions: int,
        config: DQNConfig,
        device: torch.device | None = None,
    ) -> None:
        self.n_actions = n_actions
        self.config = config
        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")

        self.net = DQN(n_observations, n_actions).to(self.device)
        self.target_net = DQN(n_observations, n_actions).to(self.device)
        self.target_net.load_state_dict(self.net.state_dict())
        self.target_net.eval()
        self.updates_done = 0

        self.policy = DQNGreedyPolicy(n_actions, self.net, config.eps_start, config.eps_end,
                                      config.eps_decay, config.eps_jitter, self.device)
        self.optimizer = optim.AdamW(self.net.parameters(), lr=config.lr, amsgrad=True)

    def update(self, batch: list[Transition]) -> dict[str, float]:
        states = torch.tensor([t.state for t in batch], dtype=torch.float32, device=self.device)
        actions = torch.tensor([t.action for t in batch], dtype=torch.long, device=self.device).unsqueeze(1)
        rewards = torch.tensor([t.reward for t in batch], dtype=torch.float32, device=self.device) * self.config.reward_scale
        next_states = torch.tensor([t.next_state for t in batch], dtype=torch.float32, device=self.device)
        # only reaching the finish line ends the future; a race time limit cut is not a real end
        finished = torch.tensor([t.finished for t in batch], dtype=torch.float32, device=self.device)

        q_values = self.net(states).gather(1, actions)

        with torch.no_grad():
            next_actions = self.net(next_states).argmax(dim=1, keepdim=True)
            next_q_values = self.target_net(next_states).gather(1, next_actions).squeeze(1)
        expected_q_values = rewards + self.config.gamma * next_q_values * (1.0 - finished)

        loss = nn.SmoothL1Loss()(q_values, expected_q_values.unsqueeze(1))

        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.net.parameters(), self.config.grad_clip_norm)
        self.optimizer.step()

        self.updates_done += 1
        if self.updates_done % self.config.target_update_every == 0:
            self.target_net.load_state_dict(self.net.state_dict())

        return {
            "loss": loss.item(),
            "q_mean": q_values.mean().item(),
            "q_max": q_values.max().item(),
        }
