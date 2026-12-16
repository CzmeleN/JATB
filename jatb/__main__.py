"""
    Usage: poetry run jatb
        <name of file to load the best individual from>
        [port]
        [game speed]
"""

import sys
from pathlib import Path

from jatb.game.reward_function import IRewardFunction, SpeedProgressRewardFunction
from jatb.io.input_handler import IInputHandler, InputHandler0
from jatb.io.output_handler import IOutputHandler, OutputHandler0
from jatb.policy import NeatPolicy
from jatb.scheduler import Scheduler
from jatb.trainer import NeatTrainer

DEFAULT_PORT = 8450
DEFAULT_SPEED = 1.0
MAP_NAME = "White/A01-Race.Challenge.Gbx"
MAPS_DIR = Path(__file__).resolve().parent / "maps"
MAX_RACE_TIME_MS = 40_000

GAME_SETTINGS = (
    "set unfocused_fps_limit false",
    "set skip_map_load_screens true",
    "set disable_forced_camera true",
    "set autorewind false",
)

def args_handler() -> tuple[str, int, float]:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    load_path = sys.argv[1]
    port = int(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_PORT
    speed = float(sys.argv[3]) if len(sys.argv) > 3 else DEFAULT_SPEED
    return load_path, port, speed

def load_policy(load_path: str, input_handler: IInputHandler) -> NeatPolicy:
    policy = NeatPolicy.from_genome(NeatTrainer.load_best_genome(load_path))
    if policy.get_input_size() != input_handler.get_input_size():
        raise ValueError(f"the genome has {policy.get_input_size()} inputs, but the input handler provides "
                         f"{input_handler.get_input_size()}; the save file comes from a different input layout")
    return policy

def main() -> None:
    load_path, port, speed = args_handler()

    reward_function: IRewardFunction = SpeedProgressRewardFunction()
    input_handler: IInputHandler = InputHandler0()
    output_handler: IOutputHandler = OutputHandler0()
    policy = load_policy(load_path, input_handler)

    scheduler = Scheduler(reward_function,
                          input_handler,
                          output_handler,
                          MAP_NAME,
                          str(MAPS_DIR),
                          "centerline.csv",
                          "tags.csv",
                          num_instances=1,
                          base_port=port,
                          max_race_time_ms=MAX_RACE_TIME_MS,
                          start_cmds=(*GAME_SETTINGS, f"set speed {speed:g}"))

    try:
        result = scheduler.run_games([policy])[0]
        print(f"reward: {result.total_reward:.3f}, steps: {result.steps}, "
              f"finished: {'yes' if result.finished else 'no'}")
    finally:
        scheduler.close_games()

if __name__ == "__main__":
    main()
