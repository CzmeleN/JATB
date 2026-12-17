from contextlib import nullcontext
from dataclasses import asdict
from pathlib import Path
from statistics import mean

import torch
import wandb

from jatb.scheduler import IScheduler, Transition
from jatb.trainer.dqn_agent import DQNAgent
from jatb.trainer.dqn_config import DQNConfig
from jatb.trainer.Itrainer import ITrainer
from jatb.trainer.replay_memory import ReplayMemory

REPLAY_BUFFER_FILENAME = "replay_buffer.pt"

class DQNTrainer(ITrainer):
    def __init__(self, scheduler: IScheduler, config: DQNConfig) -> None:
        super().__init__(scheduler)
        self.config = config
        self.agent = DQNAgent(scheduler.get_input_size(), scheduler.get_output_size(), config)
        self.replay_buffer = ReplayMemory(config.buffer_capacity)
        self.total_steps = 0
        self.start_iteration = 0

    def train(self) -> None:
        # the wandb run's context manager marks the run as failed if training raises (or Ctrl+C)
        with self._init_wandb() or nullcontext() as run:
            for iteration in range(self.start_iteration, self.config.num_iterations):
                self.agent.policy.steps_done = self.total_steps
                transitions = self.scheduler.collect_steps(self.agent.policy.for_episode, num_steps=self.config.steps_per_collect)
                self.replay_buffer.extend(transitions)
                self.total_steps += len(transitions)

                metrics = self._collect_metrics(transitions)

                # warmup: don't learn until the buffer holds at least one batch
                if len(self.replay_buffer) >= self.config.batch_size:
                    updates = [self.agent.update(self.replay_buffer.sample(self.config.batch_size))
                               for _ in range(self.config.updates_per_collect)]
                    if updates:
                        metrics["train/loss"] = mean(u["loss"] for u in updates)
                        metrics["train/q_mean"] = mean(u["q_mean"] for u in updates)
                        metrics["train/q_max"] = max(u["q_max"] for u in updates)

                if run is not None:
                    run.log(metrics, step=iteration)

                done_iterations = iteration + 1
                if self.config.checkpoint_dir is not None and (
                        done_iterations % self.config.checkpoint_every == 0
                        or done_iterations == self.config.num_iterations):
                    self.save_checkpoint(done_iterations)

    def save_checkpoint(self, iteration: int) -> Path:
        run_dir = Path(self.config.checkpoint_dir) / (self.config.wandb_run_name or "dqn")
        run_dir.mkdir(parents=True, exist_ok=True)
        path = run_dir / f"iter_{iteration:05d}.pt"
        torch.save({
            "config": asdict(self.config),
            "iteration": iteration,
            "total_steps": self.total_steps,
            "updates_done": self.agent.updates_done,
            "net": self.agent.net.state_dict(),
            "target_net": self.agent.target_net.state_dict(),
            "optimizer": self.agent.optimizer.state_dict(),
        }, path)
        self.replay_buffer.save(run_dir / REPLAY_BUFFER_FILENAME)
        print(f"checkpoint saved: {path}")
        return path

    def load_checkpoint(self, path: str | Path) -> None:
        checkpoint = torch.load(path, map_location=self.agent.device)
        self.agent.net.load_state_dict(checkpoint["net"])
        self.agent.target_net.load_state_dict(checkpoint["target_net"])
        self.agent.optimizer.load_state_dict(checkpoint["optimizer"])
        self.agent.updates_done = checkpoint["updates_done"]
        self.total_steps = checkpoint["total_steps"]
        self.start_iteration = checkpoint["iteration"]
        buffer_path = Path(path).parent / REPLAY_BUFFER_FILENAME
        if buffer_path.exists():
            self.replay_buffer.load(buffer_path)

    def _init_wandb(self):
        if self.config.wandb_project is None:
            print("Weights & Biases logging is off: set wandb_project in DQNConfig to turn it on")
            return None

        return wandb.init(
            project=self.config.wandb_project,
            name=self.config.wandb_run_name,
            config={"algorithm": "DQN", **asdict(self.config)},
            settings=wandb.Settings(finish_timeout=60),
        )

    def _collect_metrics(self, transitions: list[Transition]) -> dict[str, float]:
        """Stats of the episodes collected in this iteration (collect_steps returns whole episodes)."""
        episodes = sum(t.done for t in transitions)
        metrics = {
            "collect/steps": len(transitions),
            "collect/total_steps": self.total_steps,
            "collect/episodes": episodes,
            "collect/reached_finish": sum(t.finished for t in transitions),
            "train/epsilon": self.agent.policy.epsilon(),
            "buffer/size": len(self.replay_buffer),
        }
        if episodes > 0:
            metrics["collect/mean_episode_reward"] = sum(t.reward for t in transitions) / episodes
            metrics["collect/mean_episode_length"] = len(transitions) / episodes
        return metrics
