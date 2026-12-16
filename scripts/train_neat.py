"""
    Usage: poetry run python scripts/train_neat.py
        <name of file to save training result>
        <number of epochs>
        [port]
        [if you want to continue training: name of file to load results from]
"""

import sys
from pathlib import Path

from jatb.trainer import NeatTrainer
from jatb.scheduler import Scheduler
from jatb.game.reward_function import IRewardFunction, ProgressRewardFunction, CenterlineProgressRewardFunction, SpeedProgressRewardFunction
from jatb.io.input_handler import IInputHandler, InputHandler0
from jatb.io.output_handler import IOutputHandler, OutputHandler0

DEFAULT_PORT = 8450
NUM_INSTANCES = 6
MAP_NAME = "White/A01-Race.Challenge.Gbx"
MAPS_DIR = Path(__file__).resolve().parents[1] / "jatb" / "maps"
MAX_RACE_TIME_MS = 40_000

GAME_SETTINGS = (
    "set unfocused_fps_limit false",
    "set skip_map_load_screens true",
    "set disable_forced_camera true",
    "set autorewind false",
    "set speed 8",
)

def args_handler() -> tuple[str, int, int, bool, str]:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    save_path = sys.argv[1]
    epochs = int(sys.argv[2])
    port = int(sys.argv[3]) if len(sys.argv) > 3 else DEFAULT_PORT
    load_path = sys.argv[4] if len(sys.argv) > 4 else ""
    return save_path, epochs, port, bool(load_path), load_path

if __name__ == "__main__":
    save_path, epochs, port, continue_training, load_path = args_handler()

    reward_function: IRewardFunction = SpeedProgressRewardFunction()
    input_handler: IInputHandler = InputHandler0()
    output_handler: IOutputHandler = OutputHandler0()

    scheduler = Scheduler(reward_function,
                          input_handler,
                          output_handler,
                          MAP_NAME,
                          str(MAPS_DIR),
                          "centerline.csv",
                          "tags.csv",
                          num_instances=NUM_INSTANCES,
                          base_port=port,
                          max_race_time_ms=MAX_RACE_TIME_MS,
                          start_cmds=GAME_SETTINGS)

    try:
        trainer = NeatTrainer(scheduler, epochs, save_path, continue_training, load_path)
        trainer.train()
    finally:
        scheduler.close_games()
