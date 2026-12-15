"""
DQN training on 4 TMNF instances, logged to W&B.
usage: poetry run python scripts/train_dqn.py [checkpoint.pt]
       checkpoint.pt - resume training from this checkpoint
"""
import sys

from jatb.__main__ import GAME_SETTINGS
from jatb.game.reward_function import ProgressRewardFunction
from jatb.io.input_handler import InputHandler0
from jatb.io.output_handler import OutputHandler0
from jatb.scheduler import Scheduler
from jatb.trackmania_interface.map_data_provider import MAPS_DIR, CENTERLINE_FILENAME, TAGS_FILENAME
from jatb.trainer.dqn_config import DQNConfig
from jatb.trainer.dqn_trainer import DQNTrainer

def main() -> None:
    resume_from = sys.argv[1] if len(sys.argv) > 1 else None
    input_handler = InputHandler0()
    output_handler = OutputHandler0()
    scheduler = Scheduler(ProgressRewardFunction(),
                          input_handler,
                          output_handler,
                          "White/A01-Race.Challenge.Gbx",
                          MAPS_DIR,
                          CENTERLINE_FILENAME,
                          TAGS_FILENAME,
                          num_instances=4,
                          max_race_time_ms=24_000,
                          start_cmds=GAME_SETTINGS)
    try:
        config = DQNConfig(num_iterations=150,
                           updates_per_collect=400,
                           buffer_capacity=100_000,
                           eps_decay=50_000,
                           eps_end=0.05,
                           wandb_project="jatb",
                           wandb_run_name="dqn-4cars")
        trainer = DQNTrainer(scheduler, config)
        if resume_from is not None:
            trainer.load_checkpoint(resume_from)
        trainer.train()

        buffer = list(trainer.replay_buffer.memory)
        print(f"collected {trainer.total_steps} transitions in total; "
              f"replay buffer holds the last {len(buffer)}: "
              f"episodes ended: {sum(t.done for t in buffer)}, "
              f"reached finish: {sum(t.finished for t in buffer)}")
    finally:
        scheduler.close_games()

if __name__ == "__main__":
    main()
