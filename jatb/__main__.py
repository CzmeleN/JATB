from jatb.game.reward_function import IRewardFunction, ProgressRewardFunction
from jatb.io.output_handler import IOutputHandler, OutputHandler0
from jatb.io.input_handler import IInputHandler, InputHandler0
from jatb.policy import IPolicy, RandomPolicy
from jatb.scheduler import Scheduler
from jatb.trackmania_interface.map_data_provider import MAPS_DIR, CENTERLINE_FILENAME, TAGS_FILENAME

GAME_SETTINGS = (
    "set unfocused_fps_limit false",
    "set skip_map_load_screens true",
    "set disable_forced_camera true",
    "set autorewind false",
)

NUM_INSTANCES = 4

def main() -> None:
    reward_function: IRewardFunction = ProgressRewardFunction()
    input_handler: IInputHandler = InputHandler0()
    output_handler: IOutputHandler = OutputHandler0()
    policy: IPolicy = RandomPolicy(output_handler.get_output_size())

    scheduler: Scheduler = Scheduler(reward_function,
                                     input_handler,
                                     output_handler,
                                     "White/A01-Race.Challenge.Gbx",
                                     MAPS_DIR,
                                     CENTERLINE_FILENAME,
                                     TAGS_FILENAME,
                                     num_instances=NUM_INSTANCES,
                                     start_cmds=GAME_SETTINGS)

    for epoch in range(10):
        results = scheduler.run_games([policy for _ in range(NUM_INSTANCES)])
        print(epoch, [r.total_reward for r in results])

    scheduler.close_games()

    # game.launch()
    # while not game.is_finished:
    #     print("next step")
    #     observations: list[float] = game.get_observations()
    #     # print("obs done",end='')
    #     policy_output: list[float] = policy.predict(observations)
    #     # print("predict done",end='')
    #     step_result: StepResult = game.make_step(policy_output)
    #     # print("result got")
    #     sleep(0.25)
    #
    # print(game.is_finished)

if __name__ == "__main__":
    main()
