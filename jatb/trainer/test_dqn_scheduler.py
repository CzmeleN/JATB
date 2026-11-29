from jatb.__main__ import GAME_SETTINGS
from jatb.game.reward_function import DummyRewardFunction
from jatb.io.input_handler import InputHandler0
from jatb.io.output_handler import OutputHandler0
from jatb.scheduler import Scheduler
from jatb.trainer.dqn_trainer import DQNTrainer

def test_dqn_on_real_tmnf():
    input_handler = InputHandler0()
    output_handler = OutputHandler0()
    scheduler = Scheduler(DummyRewardFunction(),
                          input_handler,
                          output_handler,
                          "White/A01-Race.Challenge.Gbx",
                          num_instances=4,
                          max_race_time_ms=10_000,
                          start_cmds=GAME_SETTINGS)
    try:
        # one iteration is ~13 s (10 s race + restart and countdown), so 70 iterations is ~15 min
        num_iterations = 70
        steps_per_collect = 400
        trainer = DQNTrainer(scheduler,
                             num_iterations=num_iterations,
                             steps_per_collect=steps_per_collect,
                             updates_per_collect=1,
                             batch_size=32,
                             n_actions=output_handler.get_output_size(),
                             n_observations=input_handler.get_input_size(),
                             wandb_project="jatb",
                             wandb_run_name="dqn-4cars-15min")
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
