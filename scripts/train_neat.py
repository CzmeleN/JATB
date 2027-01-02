"""
    Usage: poetry run train_neat
        <name of file to save training result>
        <number of epochs>
        [port]
        [if you want to continue training: name of file to load results from]
"""

import sys

from jatb.trainer import NeatTrainer
from jatb.scheduler import Scheduler
from jatb.game.reward_function import IRewardFunction, ProgressRewardFunction, CenterlineProgressRewardFunction, SpeedProgressRewardFunction
from jatb.io.input_handler import IInputHandler, InputHandler0, InputHandler1, InputHandler2, InputHandler3, InputHandler4, InputHandler5, InputHandler6
from jatb.io.output_handler import IOutputHandler, OutputHandler0, OutputHandler1, OutputHandler2
from jatb.config import GAME_SETTINGS, MAP_NAME, MAPS_DIR, CENTERLINE_FILENAME, TAGS_FILENAME, MAX_RACE_TIME_MS

DEFAULT_PORT = 8450
NUM_INSTANCES = 6

def args_handler() -> tuple[str, int, int, bool, str]:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    save_path = sys.argv[1]
    epochs = int(sys.argv[2])
    port = int(sys.argv[3]) if len(sys.argv) > 3 else DEFAULT_PORT
    load_path = sys.argv[4] if len(sys.argv) > 4 else ""
    return save_path, epochs, port, bool(load_path), load_path
 
def main() -> None:
    save_path, epochs, port, continue_training, load_path = args_handler()

    reward_function: IRewardFunction = SpeedProgressRewardFunction()
    input_handler: IInputHandler = InputHandler6()
    output_handler: IOutputHandler = OutputHandler2()

    scheduler = Scheduler(reward_function,
                          input_handler,
                          output_handler,
                          MAP_NAME,
                          MAPS_DIR,
                          CENTERLINE_FILENAME,
                          TAGS_FILENAME,
                          num_instances=NUM_INSTANCES,
                          base_port=port,
                          max_race_time_ms=MAX_RACE_TIME_MS,
                          start_cmds=(*GAME_SETTINGS, "set speed 8"))

    try:
        trainer = NeatTrainer(scheduler, epochs, save_path, continue_training, load_path)
        trainer.train()
    finally:
        scheduler.close_games()

if __name__ == "__main__":
    main()
