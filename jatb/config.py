
from pathlib import Path

MAPS_DIR: Path = Path(__file__).resolve().parent / "maps"
MAP_NAME: str = "White/A04-Acrobatic.Challenge.Gbx"
CENTERLINE_FILENAME: str = "centerline.csv"
TAGS_FILENAME: str = "tags.csv"
MAX_RACE_TIME_MS: int = 15_000

GAME_SETTINGS: tuple[str, ...] = (
    "set unfocused_fps_limit false",
    "set skip_map_load_screens true",
    "set disable_forced_camera true",
    "set autorewind false",
    "set jatb_lockstep 1",
)
