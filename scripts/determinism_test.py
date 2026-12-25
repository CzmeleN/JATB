"""
    Drives the best NEAT individual many times on several game instances at once
    and checks whether every run gives the same result.

    Usage: poetry run python scripts/determinism_test.py
        <NEAT training save file>
        [number of game instances, default 1]
        [runs per instance, default 3]
        [game speed, default 1]
        [first port, default 8450]
"""

import sys
import time
from collections import Counter

from jatb.config import GAME_SETTINGS, MAP_NAME, MAPS_DIR, CENTERLINE_FILENAME, TAGS_FILENAME, MAX_RACE_TIME_MS
from jatb.game.reward_function import SpeedProgressRewardFunction
from jatb.io.input_handler import InputHandler1, InputHandler2, InputHandler3
from jatb.io.output_handler import OutputHandler0, OutputHandler1, OutputHandler2
from jatb.policy import NeatPolicy
from jatb.scheduler import GameResult, Scheduler
from jatb.trainer import NeatTrainer

STEP_MS = 50


def args_handler() -> tuple[str, int, int, float, int]:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    load_path = sys.argv[1]
    instances = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    runs_per_instance = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    speed = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
    port = int(sys.argv[5]) if len(sys.argv) > 5 else 8450
    return load_path, instances, runs_per_instance, speed, port


def outcome(result: GameResult) -> tuple[float, int, bool]:
    """what must be identical between runs"""
    return round(result.total_reward, 6), result.steps, result.finished


if __name__ == "__main__":
    load_path, instances, runs_per_instance, speed, port = args_handler()

    policy = NeatPolicy.from_genome(NeatTrainer.load_best_genome(load_path))
    scheduler = Scheduler(SpeedProgressRewardFunction(),
                          InputHandler3(),
                          OutputHandler2(),
                          MAP_NAME,
                          MAPS_DIR,
                          CENTERLINE_FILENAME,
                          TAGS_FILENAME,
                          num_instances=instances,
                          base_port=port,
                          max_race_time_ms=MAX_RACE_TIME_MS,
                          start_cmds=(*GAME_SETTINGS, f"set speed {speed:g}"))

    try:
        warmup = scheduler.run_games([policy] * instances)

        start = time.monotonic()
        results = scheduler.run_games([policy] * (instances * runs_per_instance))
        wall_s = time.monotonic() - start

        print(f"\n{instances} instance(s), speed {speed:g}")
        for label, batch in (("warm-up (first race on each instance)", warmup), ("measured", results)):
            print(f"{label}: {len(batch)} runs")
            for (reward, steps, finished), count in Counter(outcome(r) for r in batch).most_common():
                print(f"  {count:3d} x  reward {reward:.1f}, time {steps * STEP_MS / 1000:.2f} s, finished {finished}")

        counts = Counter(outcome(r) for r in [*warmup, *results])
        game_s = sum(r.steps for r in results) * STEP_MS / 1000
        print(f"\n{'DETERMINISTIC' if len(counts) == 1 else 'NOT deterministic'}: "
              f"{len(counts)} different outcome(s)")
        print(f"measured runs: {wall_s:.1f} s wall time for {game_s:.1f} s of racing "
              f"(x{game_s / wall_s:.1f} in total, x{game_s / wall_s / instances:.1f} per instance)")
    finally:
        scheduler.close_games()
