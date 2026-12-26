import math

POS_MIN, POS_MAX = 0.0, 1300.0
SPEED_MAX = 277.8
ORIENT_MAX = 1.0
HEADING_MAX = 1.0
TURN_RATE_MAX = 1.0
ANG_VEL_MAX = 5.0
GEAR_MIN, GEAR_MAX = 0, 5
CENTERLINE_DIST_MAX = 20.0
CORNER_DIST_MAX = 400.0
CORNER_DIR_MIN, CORNER_DIR_MAX = -1.0, 1.0
CHECKPOINT_DIST_MAX = 800.0
LOOKAHEAD_DISTANCES_I3_M: tuple[float, ...] = (15.0, 30.0, 60.0)
LOOKAHEAD_DISTANCES_I4_M: tuple[float, ...] = (90.0, 120.0)
LOOKAHEAD_DISTANCES_M: tuple[float, ...] = LOOKAHEAD_DISTANCES_I3_M + LOOKAHEAD_DISTANCES_I4_M
ANALOG_INPUT_MAX = 65536

# TODO move both to utils if needed elsewhere
def clamp_and_normalize_float(min: float, max: float, val: float) -> float:
    if val < min:
        val = min
    elif val > max:
        val = max
    return (val - min) / (max - min)

def clamp_and_normalize_vec3(min: float, max: float, val: tuple[float, float, float]) -> tuple[float, float, float]:
    x, y, z = val
    return (clamp_and_normalize_float(min, max, x),
            clamp_and_normalize_float(min, max, y),
            clamp_and_normalize_float(min, max, z))

class GameState:
    """
        class to represetn all relevant game state informations.
        * position - x, y, z: [0, 1300] float
        * velocity - x, y, z: [-277.8, 277.8] float # value comes from TMInterface's MaxLinearSpeed, on White maps |max| is about 150 from testing
        * current_local_speed - x, y, z: [-277.8, 277.8] float # as above, speed relative to the car's orientation, but delayed by a tick
        * orientation_forward - x, y, z: [-1, 1] float
        * orientation_up - x, y, z: [-1, 1] float
        * angular velocity x, y, z: [-100, 100] float # value comes from TMInterface's AngularVelocityLimit, |ang_vel| didn't exceed 10 in testing - normalize to it, avg. is much lower
        * gear: [0..5] int # 0 when reversing, there's also (skipped) RearGear
        * turning rate: [-1, 1] float
        * orientation_track - x, y, z: [-1, 1] float
        * heading_track - sin, cos: [-1, 1] float
        * centerline lateral distance: [-1850, 1850]
        * centerline vertical distance: [-1850, 1850] # not implemented yet
        * distance to next corner: [0, 1850] float
        * distance between next corner and next next corner: [0, 1850] float
        * next corner direction: {-1, 0, 1}
        * next next corner direction: {-1, 0, 1}
        * distance to next checkpoint / finish: [0, 1850] float
        * checkpoints passed: [0..6] int # 6 is max on White
        * is_finished - bool
        * progress: [0, 1] float
    """

    def __init__(self):
        self.__position: tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.__position_raw: tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.__velocity: tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.__current_local_speed: tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.__rotation: tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.__orientation_forward: tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.__orientation_forward_raw: tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.__orientation_up: tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.__orientation_track: tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.__orientation_track_raw: tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.__angular_velocity: tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.__gear: float = 0.0
        self.__turning_rate: float = 0.0
        self.__heading_track: tuple[float, float] = (0.0, 0.0)
        self.__centerline_lateral_distance: float = 0.0
        self.__centerline_vertical_distance: float = 0.0
        self.__distance_to_next_corner: float = 0.0
        self.__distance_between_next_corners: float = 0.0
        self.__next_corner_direction: float = 0.0
        self.__next_next_corner_direction: float = 0.0
        self.__distance_to_next_checkpoint: float = 0.0
        self.__checkpoints_passed: int = 0
        self.__is_finished: bool = False
        self.__progress: float = 0.0
        self.__centerline_lateral_distance_m: float = 0.0
        self.__track_distance_m: float = 0.0
        self.__race_time_ms: int = 0
        self.__line_penalty: float = 0.0
        self.__lookahead_angles: dict[float, float] = {distance: 0.0 for distance in LOOKAHEAD_DISTANCES_M}
        self.__last_steer: float = 0.0
        self.__last_gas: float = 0.0
        self.__wall_contacts: int = 0

    @staticmethod
    def _validate_vector3(value: tuple[float, float, float]) -> None:
        if not isinstance(value, tuple) or len(value) != 3:
            raise ValueError("Expected a tuple containing exactly 3 values")

    # is_finished
    def set_is_finished(self, value: bool) -> None:
        self.__is_finished = value

    def get_is_finished(self) -> bool:
        return self.__is_finished

    # position
    @staticmethod
    def __normalize_position(value: tuple[float, float, float]) -> tuple[float, float, float]:
        return clamp_and_normalize_vec3(POS_MIN, POS_MAX, value)

    def set_position(self, value: tuple[float, float, float]) -> None:
        self._validate_vector3(value)
        self.__position_raw = value
        self.__position = GameState.__normalize_position(value)

    def get_position(self) -> tuple[float, float, float]:
        return self.__position

    def get_position_raw(self) -> tuple[float, float, float]:
        return self.__position_raw

    # velocity
    @staticmethod
    def __normalize_velocity(value: tuple[float, float, float]) -> tuple[float, float, float]:
        return clamp_and_normalize_vec3(-SPEED_MAX, SPEED_MAX, value)

    def set_velocity(self, value: tuple[float, float, float]) -> None:
        self._validate_vector3(value)
        self.__velocity = GameState.__normalize_velocity(value)

    def get_velocity(self) -> tuple[float, float, float]:
        return self.__velocity

    # current local speed
    @staticmethod
    def __normalize_current_local_speed(value: tuple[float, float, float]) -> tuple[float, float, float]:
        return clamp_and_normalize_vec3(-SPEED_MAX, SPEED_MAX, value)

    def set_current_local_speed(self, value: tuple[float, float, float]) -> None:
        self._validate_vector3(value)
        self.__current_local_speed = GameState.__normalize_current_local_speed(value)

    def get_current_local_speed(self) -> tuple[float, float, float]:
        return self.__current_local_speed

    # rotation
    @staticmethod
    def __normalize_rotation(value: tuple[float, float, float]) -> tuple[float, float, float]:
        return value # TODO

    def set_rotation(self, value: tuple[float, float, float]) -> None:
        self._validate_vector3(value)
        self.__rotation = GameState.__normalize_rotation(value)

    def get_rotation(self) -> tuple[float, float, float]:
        return self.__rotation

    # orientation forward
    @staticmethod
    def __normalize_orientation_forward(value: tuple[float, float, float]) -> tuple[float, float, float]:
        return clamp_and_normalize_vec3(-ORIENT_MAX, ORIENT_MAX, value)

    def set_orientation_forward(self, value: tuple[float, float, float]) -> None:
        self._validate_vector3(value)
        self.__orientation_forward_raw = value
        self.__orientation_forward = GameState.__normalize_orientation_forward(value)
        self.__update_heading_track()

    def get_orientation_forward(self) -> tuple[float, float, float]:
        return self.__orientation_forward

    def get_orientation_forward_raw(self) -> tuple[float, float, float]:
        return self.__orientation_forward_raw

    # orientation up
    @staticmethod
    def __normalize_orientation_up(value: tuple[float, float, float]) -> tuple[float, float, float]:
        return clamp_and_normalize_vec3(-ORIENT_MAX, ORIENT_MAX, value)

    def set_orientation_up(self, value: tuple[float, float, float]) -> None:
        self._validate_vector3(value)
        self.__orientation_up = GameState.__normalize_orientation_up(value)

    def get_orientation_up(self) -> tuple[float, float, float]:
        return self.__orientation_up

    # orientation track
    @staticmethod
    def __normalize_orientation_track(value: tuple[float, float, float]) -> tuple[float, float, float]:
        return clamp_and_normalize_vec3(-ORIENT_MAX, ORIENT_MAX, value)

    def set_orientation_track(self, value: tuple[float, float, float]) -> None:
        self._validate_vector3(value)
        self.__orientation_track_raw = value
        self.__orientation_track = GameState.__normalize_orientation_track(value)
        self.__update_heading_track()

    def get_orientation_track(self) -> tuple[float, float, float]:
        return self.__orientation_track

    # angular velocity
    @staticmethod
    def __normalize_angular_velocity(value: tuple[float, float, float]) -> tuple[float, float, float]:
        return clamp_and_normalize_vec3(-ANG_VEL_MAX, ANG_VEL_MAX, value)

    def set_angular_velocity(self, value: tuple[float, float, float]) -> None:
        self._validate_vector3(value)
        self.__angular_velocity = GameState.__normalize_angular_velocity(value)

    def get_angular_velocity(self) -> tuple[float, float, float]:
        return self.__angular_velocity

    # gear
    @staticmethod
    def __normalize_gear(value: int) -> float:
        return clamp_and_normalize_float(GEAR_MIN, GEAR_MAX, value)

    def set_gear(self, value: int) -> None:
        self.__gear = GameState.__normalize_gear(value)

    def get_gear(self) -> float:
        return self.__gear

    # turning rate
    @staticmethod
    def __normalize_turning_rate(value: float) -> float:
        return clamp_and_normalize_float(-TURN_RATE_MAX, TURN_RATE_MAX, value)

    def set_turning_rate(self, value: float) -> None:
        self.__turning_rate = GameState.__normalize_turning_rate(value)

    def get_turning_rate(self) -> float:
        return self.__turning_rate

    # heading track
    @staticmethod
    def __normalize_heading_track(value: tuple[float, float]) -> tuple[float, float]:
        return (clamp_and_normalize_float(-HEADING_MAX, HEADING_MAX, value[0]),
                clamp_and_normalize_float(-HEADING_MAX, HEADING_MAX, value[1]))

    def __update_heading_track(self) -> None:
        (forward_x, _, forward_z) = self.__orientation_forward_raw
        (track_x, _, track_z) = self.__orientation_track_raw

        f = (forward_x, forward_z)
        t = (track_x, track_z)

        f_dist = math.hypot(f[0], f[1])
        t_dist = math.hypot(t[0], t[1])

        if f_dist < 1e-6 or t_dist < 1e-6:
            self.__heading_track = (0.0, 1.0)
        else:
            fx, fz = f[0] / f_dist, f[1] / f_dist
            tx, tz = t[0] / t_dist, t[1] / t_dist

            cos = fx * tx + fz * tz
            sin = fx * tz - fz * tx

            self.__heading_track = (sin, cos)

        self.__heading_track = GameState.__normalize_heading_track(self.__heading_track)

    def get_heading_track(self) -> tuple[float, float]:
        return self.__heading_track

    # centerline lateral distance
    @staticmethod
    def __normalize_centerline_lateral_distance(value: float) -> float:
        return clamp_and_normalize_float(-CENTERLINE_DIST_MAX, CENTERLINE_DIST_MAX, value)

    def set_centerline_lateral_distance(self, value: float) -> None:
        self.__centerline_lateral_distance_m = value
        self.__centerline_lateral_distance = GameState.__normalize_centerline_lateral_distance(value)

    def get_centerline_lateral_distance(self) -> float:
        return self.__centerline_lateral_distance

    def get_centerline_lateral_distance_m(self) -> float:
        return self.__centerline_lateral_distance_m

    # centerline vertical distance
    @staticmethod
    def __normalize_centerline_vertical_distance(value: float) -> float:
        return clamp_and_normalize_float(-CENTERLINE_DIST_MAX, CENTERLINE_DIST_MAX, value)

    def set_centerline_vertical_distance(self, value: float) -> None:
        self.__centerline_vertical_distance = GameState.__normalize_centerline_vertical_distance(value)

    def get_centerline_vertical_distance(self) -> float:
        return self.__centerline_vertical_distance

    # distance to next corner
    @staticmethod
    def __normalize_distance_to_next_corner(value: float) -> float:
        return clamp_and_normalize_float(0.0, CORNER_DIST_MAX, value)

    def set_distance_to_next_corner(self, value: float) -> None:
        self.__distance_to_next_corner = GameState.__normalize_distance_to_next_corner(value)

    def get_distance_to_next_corner(self) -> float:
        return self.__distance_to_next_corner

    # distance between next corners
    @staticmethod
    def __normalize_distance_between_next_corners(value: float) -> float:
        return clamp_and_normalize_float(0.0, CORNER_DIST_MAX, value)

    def set_distance_between_next_corners(self, value: float) -> None:
        self.__distance_between_next_corners = GameState.__normalize_distance_between_next_corners(value)

    def get_distance_between_next_corners(self) -> float:
        return self.__distance_between_next_corners

    # next corner direction
    @staticmethod
    def __normalize_next_corner_direction(value: float) -> float:
        return clamp_and_normalize_float(CORNER_DIR_MIN, CORNER_DIR_MAX, value)

    def set_next_corner_direction(self, value: float) -> None:
        self.__next_corner_direction = GameState.__normalize_next_corner_direction(value)

    def get_next_corner_direction(self) -> float:
        return self.__next_corner_direction

    # next next corner direction
    @staticmethod
    def __normalize_next_next_corner_direction(value: float) -> float:
        return clamp_and_normalize_float(CORNER_DIR_MIN, CORNER_DIR_MAX, value)

    def set_next_next_corner_direction(self, value: float) -> None:
        self.__next_next_corner_direction = GameState.__normalize_next_next_corner_direction(value)

    def get_next_next_corner_direction(self) -> float:
        return self.__next_next_corner_direction

    # distance to next checkpoint
    @staticmethod
    def __normalize_distance_to_next_checkpoint(value: float) -> float:
        return clamp_and_normalize_float(0.0, CHECKPOINT_DIST_MAX, value)

    def set_distance_to_next_checkpoint(self, value: float) -> None:
        self.__distance_to_next_checkpoint = GameState.__normalize_distance_to_next_checkpoint(value)

    def get_distance_to_next_checkpoint(self) -> float:
        return self.__distance_to_next_checkpoint

    # checkpoints passed
    def set_checkpoints_passed(self, value: int) -> None:
        self.__checkpoints_passed = value

    def get_checkpoints_passed(self) -> int:
        return self.__checkpoints_passed

    # progress
    @staticmethod
    def __normalize_progress(value: float) -> float:
        return clamp_and_normalize_float(0.0, 1.0, value)

    def set_progress(self, value: float) -> None:
        self.__progress = self.__normalize_progress(value)

    def get_progress(self) -> float:
        return self.__progress

    # track distance
    def set_track_distance_m(self, value: float) -> None:
        self.__track_distance_m = value

    def get_track_distance_m(self) -> float:
        return self.__track_distance_m

    # race time
    def set_race_time_ms(self, value: int) -> None:
        self.__race_time_ms = value

    def get_race_time_ms(self) -> int:
        return self.__race_time_ms

    # line penalty
    def set_line_penalty(self, value: float) -> None:
        self.__line_penalty = value

    def get_line_penalty(self) -> float:
        return self.__line_penalty

    # lookahead angles
    def set_lookahead_angles(self, value: dict[float, float]) -> None:
        self.__lookahead_angles = {distance: max(-1.0, min(1.0, angle / math.pi)) for distance, angle in value.items()}

    def get_lookahead_angles(self, distances: tuple[float, ...]) -> tuple[float, ...]:
        return tuple(self.__lookahead_angles[distance] for distance in distances)

    # last action
    def set_last_action(self, steer: int, gas: int) -> None:
        self.__last_steer = max(-1.0, min(1.0, steer / ANALOG_INPUT_MAX))
        self.__last_gas = max(-1.0, min(1.0, gas / ANALOG_INPUT_MAX))

    def get_last_steer(self) -> float:
        return self.__last_steer

    def get_last_gas(self) -> float:
        return self.__last_gas

    # wall contacts
    def set_wall_contacts(self, value: int) -> None:
        self.__wall_contacts = value

    def get_wall_contacts(self) -> int:
        return self.__wall_contacts
