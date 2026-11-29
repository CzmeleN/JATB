from contextlib import nullcontext
from statistics import mean

import wandb

from jatb.scheduler import IScheduler, Transition
from jatb.trainer.dqn_agent import DQNAgent
from jatb.trainer.Itrainer import ITrainer
from jatb.trainer.replay_memory import ReplayMemory

class DQNTrainer(ITrainer):
    def __init__(
        self,
        scheduler: IScheduler,
        num_iterations: int = 100,
        steps_per_collect: int = 200,
        updates_per_collect: int = 1,
        batch_size: int = 64,
        n_actions: int = 6,
        n_observations: int = 18,
        buffer_capacity: int = 1000,
        wandb_project: str | None = None,
        wandb_run_name: str | None = None,
    ) -> None:
        super().__init__(scheduler)
        self.n_actions = n_actions
        self.n_observations = n_observations
        self.agent = DQNAgent(n_observations, n_actions)
        self.replay_buffer = ReplayMemory(buffer_capacity)
        self.num_iterations = num_iterations
        self.steps_per_collect = steps_per_collect
        self.updates_per_collect = updates_per_collect
        self.batch_size = batch_size
        self.buffer_capacity = buffer_capacity
        self.wandb_project = wandb_project
        self.wandb_run_name = wandb_run_name
        self.total_steps = 0

    def train(self) -> None:
        # the wandb run's context manager marks the run as failed if training raises (or Ctrl+C)
        with self._init_wandb() or nullcontext() as run:
            for iteration in range(self.num_iterations):
                transitions = self.scheduler.collect_steps(self.agent.policy, num_steps=self.steps_per_collect)
                self.replay_buffer.extend(transitions)
                self.total_steps += len(transitions)

                metrics = self._collect_metrics(transitions)

                # warmup: don't learn until the buffer holds at least one batch
                if len(self.replay_buffer) >= self.batch_size:
                    updates = [self.agent.update(self.replay_buffer.sample(self.batch_size))
                               for _ in range(self.updates_per_collect)]
                    if updates:
                        metrics["train/loss"] = mean(u["loss"] for u in updates)
                        metrics["train/q_mean"] = mean(u["q_mean"] for u in updates)
                        metrics["train/q_max"] = max(u["q_max"] for u in updates)

                if run is not None:
                    run.log(metrics, step=iteration)

    def _init_wandb(self):
        if self.wandb_project is None:
            print("Weights & Biases logging is off: pass wandb_project to DQNTrainer to turn it on")
            return None

        return wandb.init(
            project=self.wandb_project,
            name=self.wandb_run_name,
            config={
                "algorithm": "DQN",
                "num_iterations": self.num_iterations,
                "steps_per_collect": self.steps_per_collect,
                "updates_per_collect": self.updates_per_collect,
                "batch_size": self.batch_size,
                "buffer_capacity": self.buffer_capacity,
                "n_actions": self.n_actions,
                "n_observations": self.n_observations,
                "gamma": self.agent.gamma,
                "lr": self.agent.optimizer.param_groups[0]["lr"],
                "eps_start": self.agent.policy.eps_start,
                "eps_end": self.agent.policy.eps_end,
                "eps_decay": self.agent.policy.eps_decay,
            },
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
