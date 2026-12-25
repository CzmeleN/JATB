import math
from pathlib import Path

import pandas as pd
import numpy as np
import numpy.typing as npt
from scipy.spatial import cKDTree

from jatb.utils import Side, TagInfo

RACE_TIME_COLNAME = "race_time"
TAG_COLNAME = "tag"
X_COLNAME = "pos_x"
Z_COLNAME = "pos_z"
CHECKPOINTS_COLNAME = "checkpoints_passed"
FINISHED_COLNAME = "race_finished"
EPSILON = 1e-6
TRACK_DIRECTION_SPAN: int = 10

FloatArr = npt.NDArray[np.float64]
IntArr = npt.NDArray[np.int64]


class MapDataProvider():
    def __init__(self, map_name: str, maps_dir: Path, centerline_filename: str, tags_filename: str):
        self.map_name = map_name
        map_dir = maps_dir / map_name

        df = pd.read_csv(map_dir / centerline_filename,
                         usecols=[RACE_TIME_COLNAME, X_COLNAME, Z_COLNAME,
                                  CHECKPOINTS_COLNAME, FINISHED_COLNAME])
        self.points: FloatArr = df[[X_COLNAME, Z_COLNAME]].to_numpy(np.float64)
        self.rts: IntArr = df[RACE_TIME_COLNAME].to_numpy(np.int64)
        self.tree = cKDTree(self.points)
        self.covered: FloatArr = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(self.points, axis=0), axis=1))]
        self.length: float = max(float(self.covered[-1]), EPSILON)
        self.checkpoint_rts: IntArr = self.rts[self._find_checkpoints(
            df[CHECKPOINTS_COLNAME].to_numpy(np.int64),
            df[FINISHED_COLNAME].to_numpy(np.int64))]

        tags = pd.read_csv(map_dir / tags_filename).sort_values(RACE_TIME_COLNAME)
        self.tag_rt: IntArr = tags[RACE_TIME_COLNAME].to_numpy(np.int64)
        self.tag_name: list[str] = tags[TAG_COLNAME].tolist()

    def _find_checkpoints(self, passed: IntArr, finished: IntArr) -> IntArr:
        """updates ids of centerline points where a checkpoint was reached"""
        after_finish_ids = np.flatnonzero(np.diff(finished) > 0) + 1
        # if the centerline .csv ends before the finish flag is set
        finish = int(after_finish_ids[0]) if len(after_finish_ids) > 0 else len(finished) - 1

        pass_ids = np.flatnonzero(np.diff(passed) > 0) + 1

        return np.append(pass_ids[pass_ids < finish], finish)

    def _dist_between(self, rt_start: int, rt_end: int) -> float:
        i, j = np.searchsorted(self.rts, [rt_start, rt_end])

        return float(self.covered[j] - self.covered[i])

    def _dist_from_segment(self, x: float, z: float, a: int) -> float:
        """dist from a segment between points a and a + 1; > 0 - to the left, < 0 - to the right"""
        a_x, a_z = self.points[a]
        ab_x, ab_z = self.points[a + 1] - self.points[a]
        aq_x, aq_z = x - a_x, z - a_z

        denom = max(ab_x * ab_x + ab_z * ab_z, EPSILON)
        t = min(max((aq_x * ab_x + aq_z * ab_z) / denom, 0.0), 1.0)
        d = math.hypot(aq_x - t * ab_x, aq_z - t * ab_z)

        return d if ab_x * aq_z - ab_z * aq_x >= 0 else -d

    def query(self, x: float, z: float) -> tuple[float, float, int]:
        """returns (dist from line [m],
                    progress of the nearest point [0, 1],
                    race_time of the nearest point)"""
        _, i = self.tree.query((x, z))
        i = int(i)
        n = len(self.points)

        s1 = self._dist_from_segment(x, z, max(i - 1, 0))
        s2 = self._dist_from_segment(x, z, min(i, n - 2))
        closer = s2 if abs(s2) < abs(s1) else s1

        return closer, float(self.covered[i]) / self.length, int(self.rts[i])

    def track_direction(self, x: float, z: float) -> tuple[float, float]:
        """(dx, dz) of the centerline around the nearest point"""
        _, i = self.tree.query((x, z))
        a = self.points[max(i - TRACK_DIRECTION_SPAN, 0)]
        b = self.points[min(i + TRACK_DIRECTION_SPAN, len(self.points) - 1)]
        return float(b[0] - a[0]), float(b[1] - a[1])

    def distance_to_next_checkpoint(self, race_time: int) -> float:
        """distance along the centerline [m], 0 after the finish"""
        i = self.checkpoints_behind(race_time)
        if i == len(self.checkpoint_rts):
            return 0.0

        return self._dist_between(race_time, int(self.checkpoint_rts[i]))

    def checkpoints_behind(self, race_time: int) -> int:
        """number of checkpoints lying on the centerline behind"""
        return int(np.searchsorted(self.checkpoint_rts, race_time, side="right"))

    def try_get_next_tag(self, race_time: int) -> TagInfo | None:
        i = int(np.searchsorted(self.tag_rt, race_time, side="right"))
        if i == len(self.tag_rt):
            return None

        rt = int(self.tag_rt[i])
        name = self.tag_name[i]
        side: Side = Side.LEFT if name.startswith("left") else \
              Side.RIGHT if name.startswith("right") else Side.NONE

        return TagInfo(rt, name, side, self._dist_between(race_time, rt))

    def try_get_next_next_tag(self, race_time: int) -> TagInfo | None:
        first = self.try_get_next_tag(race_time)
        if first is None:
            return None

        second = self.try_get_next_tag(first.race_time)
        if second is None:
            return None

        # distance from the last tag as expected by GameState
        return TagInfo(second.race_time, second.tag, second.side, second.distance)

    def lookahead_point(self, x: float, z: float, distance_m: float) -> tuple[float, float]:
        """centerline point distance_m [m] ahead of the nearest point"""
        _, i = self.tree.query((x, z))
        j = int(np.searchsorted(self.covered, self.covered[int(i)] + distance_m))
        px, pz = self.points[min(j, len(self.points) - 1)]
        return float(px), float(pz)
