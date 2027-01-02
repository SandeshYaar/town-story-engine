"""Bounce engine runner: scene script -> baked JSON -> Blender frames -> captions -> MP4 + contact sheet.

    python bounce/run.py bounce/scenes/demo.py                    # 24 fps, 540x960 preview
    python bounce/run.py bounce/scenes/demo.py --fps 24 --res 1080x1920 --samples 32 --out bounce/out/demo_final
    python bounce/run.py bounce/scenes/walk.py --sheet-only        # bake + render, sheet of every frame, no mp4
    python bounce/run.py bounce/scenes/walk.py --curves            # also plot the channel curves (no Blender)

A scene script defines build() -> anim.Scene (see scenes/demo.py).
Outputs in --out (default bounce/out/<scene name>): bake.json, frames/0001.png..., sheet_NN.jpg, out.mp4,
curves.png.
"""
import argparse
import glob
import importlib.util
import json
import math
import os
import subprocess
import sys


def _settings():
    """The project's settings.py (finds Blender on Windows, Mac and Linux)."""
    import importlib.util
    p = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "settings.py"))
    spec = importlib.util.spec_from_file_location("settings", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "core"))
sys.path.insert(0, os.path.join(HERE, "moves"))
sys.path.insert(0, os.path.join(HERE, "tools"))
import anim  # noqa: E402



def blender_exe():
    return _settings().blender_exe()


def load_scene(path):
    spec = importlib.util.spec_from_file_location("scene_mod", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--res", default="540x960")
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--blur", type=float, default=0.0)  # reference: no motion blur
    ap.add_argument("--dof", type=float, default=0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--frames", default=None, help="a-b (1-based) render only these")
    ap.add_argument("--fresh", action="store_true", help="start a new raw frame cache")
    ap.add_argument("--plot", action="store_true", help="also write curve plots")
    ap.add_argument("--curves", action="store_true", help="plot channel curves only, no render")
    ap.add_argument("--sheet-only", action="store_true")
    ap.add_argument("--quality", default=None, help="preview | final (renderer default: auto by resolution)")
    ap.add_argument("--look", default=None, help="look preset override: day | night | interior")
    args = ap.parse_args()

    sc = load_scene(args.scene)
    out = args.out or os.path.join(HERE, "out", sc.name)
    os.makedirs(out, exist_ok=True)
    data = sc.bake(args.fps)
    bake = os.path.join(out, "bake.json")
    anim.save(data, bake)
    if args.plot or args.curves:
        import plot_curves
        plot_curves.plot(sc, os.path.join(out, "curves.png"), fps=30)
    print("baked", len(data["frames"]), "frames ->", bake)
    if args.curves:
        return

    import shutil
    from pathlib import Path
    import frame_cache as cache

    fdir = os.path.join(out, "frames")
    exe = blender_exe()
    renderer = os.path.join(HERE, "render", "blender_render.py")
    cmd = [exe, "-b", "--python-exit-code", "1", "--python", renderer, "--", bake]
    tail = ["--res", args.res, "--samples", str(args.samples),
            "--blur", str(args.blur), "--dof", str(args.dof)]
    if args.quality:
        tail += ["--quality", args.quality]
    if args.look:
        tail += ["--look", args.look]
    if args.frames:
        # Explicit frame ranges remain available for interactive tests.
        os.makedirs(fdir, exist_ok=True)
        r = subprocess.run(cmd + [fdir] + tail + ["--frames", args.frames],
                           capture_output=True, text=True)
        if r.returncode or "RENDERED" not in r.stdout:
            sys.exit((r.stdout[-3000:] + r.stderr[-3000:]) or "render failed")
    else:
        raw = os.path.join(out, "raw_frames")
        options = dict(res=args.res, samples=args.samples, blur=args.blur, dof=args.dof,
                       quality=args.quality, look=args.look,
                       env={k: os.environ.get(k) for k in
                            ("TOWN_GEOMETRY", "TOWN_CPU_PROFILE", "TOWN_CPU_THREADS", "PAINTED")})
        key = cache.signature(bake, ROOT, options, exe)
        if args.fresh:
            import uuid
            if os.path.isdir(raw):
                os.rename(raw, raw + "-old-" + uuid.uuid4().hex[:8])
        cache.prepare(raw, os.path.join(out, "raw_frames.key"), key)
        size = tuple(int(x) for x in args.res.split("x"))
        cache.render_ranges(cmd + [raw] + tail, raw, len(data["frames"]), size,
                            os.path.join(out, "blender.log"))
        # Postprocessing is in-place, so never draw captions onto the raw cache.
        os.makedirs(fdir, exist_ok=True)
        for f in glob.glob(os.path.join(fdir, "[0-9]*.png")):
            os.remove(f)
        for i in range(1, len(data["frames"]) + 1):
            shutil.copyfile(os.path.join(raw, f"{i:04d}.png"), os.path.join(fdir, f"{i:04d}.png"))

    import post
    post.captions(fdir, data)
    post.sheet(fdir, out, data["fps"])
    if not args.sheet_only:
        post.encode(fdir, os.path.join(out, "out.mp4"), data["fps"])
    print("done ->", out)


if __name__ == "__main__":
    main()
