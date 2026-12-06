from dataclasses import dataclass

@dataclass
class DQNConfig:
    num_iterations: int = 100
    steps_per_collect: int = 200
    updates_per_collect: int = 1
    batch_size: int = 64
    buffer_capacity: int = 1000
    reward_scale: float = 100.0
    gamma: float = 0.99
    lr: float = 3e-4
    target_update_every: int = 250
    grad_clip_norm: float = 10.0
    eps_start: float = 0.9
    eps_end: float = 0.01
    eps_decay: float = 2500
    eps_jitter: float = 0.8
    wandb_project: str | None = None
    wandb_run_name: str | None = None
    checkpoint_dir: str | None = "checkpoints"
    checkpoint_every: int = 10
