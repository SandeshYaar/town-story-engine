"""Benchmark two CPU profiles on the same baked frame range."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import settings
from frame_cache import valid_png


def main():
    p = argparse.ArgumentParser()
    p.add_argument("bake", type=Path)
    p.add_argument("output", type=Path, help="new directory for benchmark output")
    p.add_argument("--res", default="1080x1920")
    p.add_argument("--frames", default="60-61")
    p.add_argument("--threads", type=int, default=2)
    a = p.parse_args()
    start, end = map(int, a.frames.split("-"))
    size = tuple(map(int, a.res.split("x")))
    if start < 1 or end < start or a.threads < 1:
        p.error("Invalid frame range or thread count")
    a.output.mkdir(parents=True, exist_ok=False)
    results = []
    for profile, samples in (("baseline", 8), ("balanced", 6)):
        out = a.output.resolve() / profile
        out.mkdir()
        env = dict(os.environ, TOWN_CPU_PROFILE=profile, TOWN_CPU_THREADS=str(a.threads),
                   TOWN_GEOMETRY="1")
        cmd = [settings.blender_exe(), "-b", "--python-exit-code", "1", "--python",
               str(ROOT / "bounce/render/blender_render.py"), "--", str(a.bake.resolve()),
               str(out), "--res", a.res, "--samples", str(samples), "--frames", a.frames]
        t = time.perf_counter()
        with (out / "render.log").open("w", encoding="utf8") as log:
            subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        seconds = time.perf_counter() - t
        if not all(valid_png(out / f"{i:04d}.png", size) for i in range(start, end + 1)):
            raise RuntimeError(f"Incomplete {profile} frames")
        results.append(dict(profile=profile, seconds=round(seconds, 2),
                            frames=end-start+1, seconds_per_frame=round(seconds/(end-start+1), 2)))
        print(results[-1], flush=True)
    (a.output / "results.json").write_text(json.dumps(results, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
