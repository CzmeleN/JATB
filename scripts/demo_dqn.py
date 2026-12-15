"""
DQN checkpoint demo on 1 TMNF instance.
usage: poetry run python scripts/demo_dqn.py <checkpoint.pt>
"""
import sys

import torch

from jatb.__main__ import GAME_SETTINGS
from jatb.game.reward_function import ProgressRewardFunction
from jatb.io.input_handler import InputHandler0
from jatb.io.output_handler import OutputHandler0
from jatb.scheduler import Scheduler
from jatb.trackmania_interface.map_data_provider import MAPS_DIR, CENTERLINE_FILENAME, TAGS_FILENAME
from jatb.trainer.dqn_agent import DQNAgent
from jatb.trainer.dqn_config import DQNConfig

def main() -> None:
    checkpoint_path = sys.argv[1]
    episodes = 3

    input_handler, output_handler = InputHandler0(), OutputHandler0()
    agent = DQNAgent(input_handler.get_input_size(), output_handler.get_output_size(),
                     DQNConfig(eps_start=0.0, eps_end=0.0, eps_jitter=0.0))
    agent.net.load_state_dict(torch.load(checkpoint_path, map_location=agent.device)["net"])
    agent.net.eval()

    scheduler = Scheduler(ProgressRewardFunction(),
                          input_handler,
                          output_handler,
                          "White/A01-Race.Challenge.Gbx",
                          MAPS_DIR,
                          CENTERLINE_FILENAME,
                          TAGS_FILENAME,
                          num_instances=1,
                          base_port=8460,
                          max_race_time_ms=24_000,
                          start_cmds=GAME_SETTINGS)
    try:
        for episode in range(episodes):
            result = scheduler.run_games([agent.policy])[0]
            print(f"episode {episode + 1}: progress {result.total_reward * 100:.1f}%, "
                  f"{result.steps} steps ({result.steps * 0.05:.1f} s), finished: {result.finished}",
                  flush=True)
    finally:
        scheduler.close_games()

if __name__ == "__main__":
    main()
