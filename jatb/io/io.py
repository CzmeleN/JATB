from . import IInputHandler, IOutputHandler
from jatb.trackmania_interface import CommManager, GameState, MapDataProvider, RecvFrame
from jatb.utils import vec3_to_tuple, Side, MAX_DISTANCE
from time import sleep
import math
from jatb.trackmania_interface.game_state import LOOKAHEAD_DISTANCES_M

RESTART_TIMEOUT_S: float = 10.0

class Io:
    def __init__(self, 
                 input_handler: IInputHandler,
                 output_handler: IOutputHandler,
                 port: int,
                 addr: str, 
                 print_cd: int, 
                 map_name: str,
                 map_data_provider: MapDataProvider,
                 start_cmds: list[str]) -> None:

        self._input_handler = input_handler
        self._output_handler = output_handler
        self._comm_manager = CommManager(port, addr, print_cd)
        self._map_data_provider = map_data_provider
        self.map_name = map_name
        self.start_cmds = start_cmds
        self._last_progress: float = 0.0

    def launch(self) -> None:
        """ you need to invoke the function before using the class"""

        self._comm_manager.connect()
        self._comm_manager.start_receiving()
        for cmd in self.start_cmds:
            self._comm_manager.send_execute(cmd)
        sleep(1)
        self._comm_manager.send_select_lvl(self.map_name)

    def restart(self) -> None:
        last_frame_id = self._comm_manager.get_latest_frame().frame_id
        self._comm_manager.send_restart()
        self._comm_manager.wait_for_frame(lambda f: f.frame_id > last_frame_id and f.race_time <= 0, RESTART_TIMEOUT_S)

    def release(self) -> None:
        self._comm_manager.send_release()

    def send_output_to_the_game(self, action: int) -> None:
        self._output_handler.send_output_to_the_game(action, self._comm_manager)
        self._comm_manager.send_step()

    def send_continuous_output_to_the_game(self, outputs: list[float]) -> None:
        self._output_handler.send_continuous_output_to_the_game(outputs, self._comm_manager)
        self._comm_manager.send_step()

    def is_continuous_output(self) -> bool:
        return self._output_handler.is_continuous

    def get_input(self, game_state: GameState) -> list[float]:
        return self._input_handler.get_input(game_state)

    def get_input_size(self) -> int:
        return self._input_handler.get_input_size()

    def get_output_size(self) -> int:
        return self._output_handler.get_output_size()

    def get_race_time(self) -> int:
        return self._race_time

    def wait_for_start(self, timeout: float = 60.0) -> None:
        frame = self._comm_manager.wait_for_frame(lambda f: f.race_time >= 0, timeout)
        self._race_time = frame.race_time
        self._last_progress = 0.0

    def __update_inplace_game_state_based_on_input_handler(self, game_state: GameState, frame: RecvFrame) -> None:
        game_state.set_position(vec3_to_tuple(frame.position))
        game_state.set_velocity(vec3_to_tuple(frame.velocity))
        game_state.set_current_local_speed(vec3_to_tuple(frame.current_local_speed))
        r = frame.rotation
        game_state.set_orientation_up((r[0].y, r[1].y, r[2].y))
        game_state.set_orientation_forward((r[0].z, r[1].z, r[2].z))
        game_state.set_angular_velocity(vec3_to_tuple(frame.angular_velocity))
        game_state.set_gear(frame.gear)
        game_state.set_turning_rate(frame.turning_rate)
        game_state.set_checkpoints_passed(frame.checkpoints_passed)
        game_state.set_is_finished(bool(frame.race_finished))
        game_state.set_wall_contacts(frame.wall_contact_ticks)
        game_state.set_last_action(self._comm_manager.last_steer, self._comm_manager.last_gas)

    def __missed_checkpoint(self, game_state: GameState, checkpoint_race_time: int) -> bool:
        if game_state.get_is_finished():
            return False
        return self._map_data_provider.checkpoints_behind(checkpoint_race_time) > game_state.get_checkpoints_passed()

    def __set_next_next_corner_to_none(self, game_state: GameState) -> None:
        game_state.set_next_next_corner_direction(0.0)
        game_state.set_distance_between_next_corners(MAX_DISTANCE)

    def __update_inplace_game_state_based_on_map_data_provider(self, game_state: GameState) -> None:
        x, y, z = game_state.get_position_raw()
        dist, progress, race_time = self._map_data_provider.query(x, z)
        game_state.set_centerline_lateral_distance(dist)

        if not self.__missed_checkpoint(game_state, race_time):
            self._last_progress = progress
        game_state.set_progress(self._last_progress)
        game_state.set_track_distance_m(self._last_progress * self._map_data_provider.length)

        game_state.set_distance_to_next_checkpoint(
            self._map_data_provider.distance_to_next_checkpoint(race_time))
        dx, dz = self._map_data_provider.track_direction(x, z)
        game_state.set_orientation_track((dx, 0.0, dz))

        fx, _, fz = game_state.get_orientation_forward_raw()
        angles: dict[float, float] = {}
        for distance in LOOKAHEAD_DISTANCES_M:
            px, pz = self._map_data_provider.lookahead_point(x, z, distance)
            vx, vz = px - x, pz - z
            angles[distance] = math.atan2(fx * vz - fz * vx, fx * vx + fz * vz)
        game_state.set_lookahead_angles(angles)

        next_tag = self._map_data_provider.try_get_next_tag(race_time)
        if next_tag is None:
            game_state.set_next_corner_direction(0.0)
            game_state.set_distance_to_next_corner(MAX_DISTANCE)
            self.__set_next_next_corner_to_none(game_state)
            return

        game_state.set_next_corner_direction(1.0 if next_tag.side == Side.LEFT else \
                                             -1.0 if next_tag.side == Side.RIGHT else 0.0)
        game_state.set_distance_to_next_corner(next_tag.distance)

        next_next_tag = self._map_data_provider.try_get_next_tag(next_tag.race_time)
        if next_next_tag is None:
            self.__set_next_next_corner_to_none(game_state)
            return

        game_state.set_next_next_corner_direction(1.0 if next_next_tag.side == Side.LEFT else \
                                                  -1.0 if next_next_tag.side == Side.RIGHT else 0.0)
        game_state.set_distance_between_next_corners(next_next_tag.distance)

    def get_game_state(self, delta_time: int) -> GameState:
        target = self._race_time + delta_time
        frame = self._comm_manager.wait_for_frame(lambda f: f.race_time >= target, timeout=2)
        self._race_time = frame.race_time
        game_state: GameState = GameState()
        finish_time = self._comm_manager.finish_race_time
        game_state.set_race_time_ms(finish_time if frame.race_finished and finish_time is not None else self._race_time)
        self.__update_inplace_game_state_based_on_input_handler(game_state, frame)
        self.__update_inplace_game_state_based_on_map_data_provider(game_state)
        return game_state

    def __del__(self) -> None:
        pass # TODO zaimplenetować zamykanie połączenia 
