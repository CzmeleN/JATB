"""
    Runs one trained bot once, without training.

    Usage: poetry run jatb
        <neat | dqn>
        <file to load: NEAT training save (.json) or DQN checkpoint (.pt)>
        [port]
        [game speed]
"""

import sys

from jatb.config import GAME_SETTINGS, MAP_NAME, MAPS_DIR, CENTERLINE_FILENAME, TAGS_FILENAME, MAX_RACE_TIME_MS
from jatb.game.reward_function import IRewardFunction, ProgressRewardFunction, SpeedProgressRewardFunction
from jatb.io.input_handler import IInputHandler, InputHandler0, InputHandler1, InputHandler2, InputHandler3, InputHandler4, InputHandler5, InputHandler6
from jatb.io.output_handler import IOutputHandler, OutputHandler0, OutputHandler1, OutputHandler2
from jatb.policy import IPolicy, NeatPolicy
from jatb.scheduler import Scheduler
from jatb.trainer import NeatTrainer

DEFAULT_PORT = 8450
DEFAULT_SPEED = 1.0
ALGORITHMS = ("neat", "dqn")

def args_handler() -> tuple[str, str, int, float]:
    """return algorithm, load_path, port, speed"""
    if len(sys.argv) < 3 or sys.argv[1] not in ALGORITHMS:
        sys.exit(__doc__)
    algorithm = sys.argv[1]
    load_path = sys.argv[2]
    port = int(sys.argv[3]) if len(sys.argv) > 3 else DEFAULT_PORT
    speed = float(sys.argv[4]) if len(sys.argv) > 4 else DEFAULT_SPEED
    return algorithm, load_path, port, speed

def load_neat_policy(load_path: str, input_handler: IInputHandler, output_handler: IOutputHandler) -> IPolicy:
    policy = NeatPolicy.from_genome(NeatTrainer.load_best_genome(load_path))
    if policy.get_input_size() != input_handler.get_input_size():
        raise ValueError(f"the genome has {policy.get_input_size()} inputs, but the input handler provides "
                         f"{input_handler.get_input_size()}; the save file comes from a different input layout")
    if policy.output_size != output_handler.get_output_size():
        raise ValueError(f"the genome has {policy.output_size} outputs, but the output handler has "
                         f"{output_handler.get_output_size()} actions; the save file comes from a different output layout")
    return policy

def load_dqn_policy(load_path: str, input_handler: IInputHandler, output_handler: IOutputHandler) -> IPolicy:
    import torch
    from jatb.trainer.dqn_agent import DQNAgent
    from jatb.trainer.dqn_config import DQNConfig

    agent = DQNAgent(input_handler.get_input_size(), output_handler.get_output_size(),
                     DQNConfig(eps_start=0.0, eps_end=0.0, eps_jitter=0.0)) 
    agent.net.load_state_dict(torch.load(load_path, map_location=agent.device)["net"])
    agent.net.eval()
    return agent.policy

def main() -> None:
    algorithm, load_path, port, speed = args_handler()

    reward_function: IRewardFunction = SpeedProgressRewardFunction()
    input_handler: IInputHandler = InputHandler6()
    output_handler: IOutputHandler = OutputHandler2()
    policy = (load_neat_policy(load_path, input_handler, output_handler) if algorithm == "neat"
              else load_dqn_policy(load_path, input_handler, output_handler))

    scheduler = Scheduler(reward_function,
                          input_handler,
                          output_handler,
                          MAP_NAME,
                          MAPS_DIR,
                          CENTERLINE_FILENAME,
                          TAGS_FILENAME,
                          num_instances=1,
                          base_port=port,
                          max_race_time_ms=MAX_RACE_TIME_MS,
                          start_cmds=(*GAME_SETTINGS, f"set speed {speed:g}"))

    try:
        result = scheduler.run_games([policy])[0]
        print(f"reward: {result.total_reward:.3f}, steps: {result.steps}, "
                f"finished: {'yes' if result.finished else 'no'}, time: {result.race_time_ms / 1000:.2f}s")
    finally:
        scheduler.close_games()

if __name__ == "__main__":
    main()
