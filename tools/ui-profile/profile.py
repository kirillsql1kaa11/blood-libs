"""Profile a built native uiprofile executable; emits machine-specific metrics, not GPU FPS."""
import argparse, json, os, platform, statistics, subprocess
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("executable", type=Path)
p.add_argument("--runs", type=int, default=3, choices=range(1, 21), metavar="1..20")
a = p.parse_args()
frames, indexes, nodes = [], [], []
for _ in range(a.runs):
    r = subprocess.run([str(a.executable.resolve())], capture_output=True, text=True, check=True)
    rr, ii = [], []
    for line in r.stdout.splitlines():
        task, count, ns = line.split(",")
        if task == "frame_ns":
            rr.append(int(ns)); nodes.append(int(count))
        elif task == "index_ns" and int(count) == 10_000:
            ii.append(int(ns))
        else:
            raise ValueError(f"Unknown record: {line}")
    if len(rr) != 120 or len(ii) != 1 or min(rr + ii) <= 0:
        raise ValueError("Incomplete benchmark; no result")
    frames.extend(rr); indexes.extend(ii)
frames.sort()
print(json.dumps({"benchmark":"virtual grid + animated native headless scene","os":platform.platform(),
                  "machine":platform.machine(),"cpu_threads":os.cpu_count(),"rows":10000,"visible":12,
                  "warmup_frames_per_run":12,"frames":len(frames),"simulated_tick_ns":16666667,
                  "index_median_ns":statistics.median(indexes),"cpu_frame_median_ns":statistics.median(frames),
                  "cpu_frame_p95_ns":frames[(95*len(frames)+99)//100-1],"peak_scene_nodes":max(nodes)},
                 indent=2))
