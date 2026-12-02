from jatb.__main__ import GAME_SETTINGS
from jatb.game.reward_function import ProgressRewardFunction
from jatb.io.input_handler import InputHandler0
from jatb.io.output_handler import OutputHandler1
from jatb.scheduler import Scheduler
from jatb.trainer.dqn_config import DQNConfig
from jatb.trainer.dqn_trainer import DQNTrainer

# checkpoint to continue from (weights, optimizer, step counters and the replay buffer next to it), None = start from scratch
RESUME_FROM: str | None = None

def test_dqn_on_real_tmnf():
    input_handler = InputHandler0()
    output_handler = OutputHandler1()
    scheduler = Scheduler(ProgressRewardFunction(),
                          input_handler,
                          output_handler,
                          "White/A01-Race.Challenge.Gbx",
                          num_instances=4,
                          max_race_time_ms=26_000,
                          start_cmds=GAME_SETTINGS)
    try:
        # one iteration is ~20-25 s with 4 cars (race usually cut early by the no-progress check, restart, updates), so 150 iterations is ~1 h (num_iterations counts the resumed ones too)
        config = DQNConfig(num_iterations=150,
                           updates_per_collect=400,
                           buffer_capacity=100_000,
                           eps_decay=50_000,
                           eps_end=0.05,
                           wandb_project="jatb",
                           wandb_run_name="dqn-4cars-gasonly")
        trainer = DQNTrainer(scheduler, config)
        if RESUME_FROM is not None:
            trainer.load_checkpoint(RESUME_FROM)
        trainer.train()

        buffer = list(trainer.replay_buffer.memory)
        print(f"collected {trainer.total_steps} transitions in total; "
              f"replay buffer holds the last {len(buffer)}: "
              f"episodes ended: {sum(t.done for t in buffer)}, "
              f"reached finish: {sum(t.finished for t in buffer)}")
    finally:
        scheduler.close_games()

if __name__ == "__main__":
    test_dqn_on_real_tmnf()
    print("test_dqn_on_real_tmnf OK")
