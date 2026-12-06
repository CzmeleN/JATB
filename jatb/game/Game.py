from dataclasses import dataclass
from jatb.game.reward_function.IReward_function import IRewardFunction
from jatb.policy import IPolicy
from jatb.trackmania_interface import MapDataProvider
from jatb.trackmania_interface import GameState
from jatb.io import IOutputHandler, IInputHandler, Io
from pathlib import Path
import os, signal
import subprocess


# TODO read from the settings or stay with the lowest possible?
VIRTUAL_DESKTOP_SIZE: str = "640x480"
SIMULATION_ONE_STEP_TIME_MS: int = 50
TMLOADER_PATH: Path = Path("~/tmnf/TMLoader/TMLoader.exe").expanduser()

@dataclass
class StepResult: 
    step_observation: list[float]
    reward: float
    is_finished: bool
    action: int

class Game:
    def __init__(self,
                 reward_function: IRewardFunction,
                 input_handler: IInputHandler,
                 output_handler: IOutputHandler,
                 map_name: str,
                 map_data_provider: MapDataProvider,
                 max_race_time_ms: int = 10_000,
                 progress_window_ms: int = 2000,
                 min_window_progress: float = 0.002,
                 port: int = 8450,
                 addr: str = "127.0.0.1",
                 print_cd: int = 50,
                 autologin: int | str = 1,
                 show_dxvk_hud: bool = False,
                 start_cmds: list[str] = []) -> None:

        self.reward_function = reward_function
        self.map_name = map_name
        self.max_race_time_ms = max_race_time_ms
        self.progress_window_ms = progress_window_ms
        self.min_window_progress = min_window_progress
        self.window_end_ms: int = progress_window_ms
        self.window_start_progress: float = 0.0
        self.current_race_time_ms: int = 0
        self.prev_game_state: GameState = GameState()
        self.is_finished: bool = False
        self.io = Io(input_handler, output_handler, port, addr, print_cd, map_name,
                     map_data_provider, start_cmds)
        self.autologin = autologin
        self.show_dxvk_hud = show_dxvk_hud
        self._tm_process = None
        self.port = port

    def get_observations(self) -> list[float]:
        return self.io.get_input(self.prev_game_state)

    def reset(self) -> None:
        self.io.restart()
        self.io.wait_for_start()
        self.current_race_time_ms = 0
        self.prev_game_state = GameState()
        self.is_finished = False
        self.window_end_ms = self.progress_window_ms
        self.window_start_progress = 0.0

    def make_step(self, policy: IPolicy, state: list[float]) -> StepResult:
        action = policy.select_action(state)
        self.io.send_output_to_the_game(action)

        new_state: GameState = self.io.get_game_state(SIMULATION_ONE_STEP_TIME_MS)
        self.current_race_time_ms = self.io.get_race_time()
        last_step_observation: list[float] = self.io.get_input(new_state)
        reward = self.reward_function.compute(self.prev_game_state, new_state)
        reached_finish = new_state.get_is_finished()
        time_limit_exceeded = self.current_race_time_ms > self.max_race_time_ms
        self.is_finished = reached_finish or time_limit_exceeded or self.__no_progress(new_state)

        # if reached_finish:
        #     print(f"finished: reached the finish line at {self.current_race_time_ms} ms")
        # elif time_limit_exceeded:
        #     print(f"done: race time limit exceeded, {self.current_race_time_ms} / {self.max_race_time_ms} ms")
        # else:
        #     print(f"curr: {self.current_race_time_ms} / {self.max_race_time_ms}")

        self.prev_game_state = new_state 
        self.current_race_time_ms += SIMULATION_ONE_STEP_TIME_MS

        return StepResult(last_step_observation, reward, self.is_finished, action)

    # TODO simple stuck heuristic: ends the episode when progress over the last window is below
    # min_window_progress; replace with proper crash / stuck detection
    def __no_progress(self, state: GameState) -> bool:
        if self.current_race_time_ms < self.window_end_ms:
            return False
        stuck = state.get_progress() - self.window_start_progress < self.min_window_progress
        self.window_start_progress = state.get_progress()
        self.window_end_ms = self.current_race_time_ms + self.progress_window_ms
        return stuck

    def __launch_trackmania(self) -> None:
        if self._tm_process is not None:
            raise RuntimeError("TMNF is already running for this instance")

        env = os.environ.copy()
        if self.show_dxvk_hud:
            env["DXVK_HUD"] = "version,fps"

        # Need to use the Wine's virtual desktop, as launching 4 instances on one made them
        # fight for focus and sometimes unable to process input on Hyprland
        # cmd = ["wine", str(TMLOADER_PATH), "run", "TmForever", "default",
        #        f"/configstring=set autologin {self.autologin}; set jatb_port {self.port}"]
        cmd = ["wine", "explorer", f"/desktop=jatb{self.port},{VIRTUAL_DESKTOP_SIZE}",
               str(TMLOADER_PATH), "run", "TmForever", "default",
               f"/configstring=set autologin {self.autologin}; set jatb_port {self.port}"]

        self._tm_process = subprocess.Popen(
            cmd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True
        )

    def close(self) -> None:
        if self._tm_process is None:
            return
        try:
            os.killpg(self._tm_process.pid, signal.SIGTERM)
            self._tm_process.wait(timeout=10)
        except ProcessLookupError:
            pass
        except subprocess.TimeoutExpired:
            os.killpg(self._tm_process.pid, signal.SIGKILL)
        self._tm_process = None

    def launch(self) -> None:
        """ you need to invoke the function before using the class"""

        self.__launch_trackmania() 
        self.io.launch()

