# CPU benchmark

Windows, i5-1235U, 15.73 GiB visible RAM, Blender 4.3.2.
The final render was left running during all tests. Benchmarks used two
CPU threads and the same baked school entrance shot. Wall time includes
Blender startup and scene loading. Other shots and thermal limits can differ.

| Resolution | Profile | Frames | Wall seconds | Seconds/frame |
|---|---|---:|---:|---:|
| 540x960 | baseline, 8 samples | 4 | 184.39 | 46.10 |
| 540x960 | balanced, 6 samples | 4 | 158.22 | 39.56 |
| 1080x1920 | baseline, 8 samples | 2 | 351.42 | 175.71 |
| 1080x1920 | balanced, 6 samples | 2 | 289.09 | 144.55 |

Balanced reduced measured wall time by about 18% at full resolution.
The inspected full-resolution pair showed similar framing and detail.
Mean absolute RGB difference was approximately 1.26/255 across channels.
This is one shot, not a guarantee for reflective or transparent scenes.
The balanced profile reduces maximum bounces from four to three and
glossy/transmission bounces from two to one. Both profiles use CPU
OpenImageDenoise, adaptive sampling at 0.08 and a 1024 texture limit.

The existing four-thread baseline render showed about 79 seconds between
recent saved frames while other tests ran. At 1,200 frames this rate implies
roughly 26 hours. Applying the measured two-thread speedup suggests roughly
22 hours for balanced at four threads, an estimate only. The two-thread
benchmark extrapolates to roughly 48 hours balanced. Encoding, scene
complexity, power limits, and background load add uncertainty.

Repeat on a baked segment from the repository root:

```powershell
python bounce/tools/benchmark_cpu.py bounce/clips/bell_story/segs/0/bake.json bounce/out/bench-new --res 1080x1920 --frames 60-61 --threads 2
```

Use a new output directory for each benchmark. Avoid running it alongside
another render when measuring isolated throughput.

## Checkpoints

Full segment renders store untouched PNGs in `raw_frames` and a fingerprint
in `raw_frames.key`. Completed PNGs are checked for dimensions and CRCs.
Rerunning the same command renders only missing or damaged frame ranges.
The `frames` directory is regenerated for captions and other postprocessing.
Changed settings, bake, renderer or asset metadata invalidate the cache.
Old caches are renamed for recovery and may use substantial disk space.
Use `--fresh` with `bounce/run.py` to start a new cache explicitly.
Legacy renders without a fingerprint are not adopted automatically.

Use `TOWN_CPU_PROFILE=baseline` for the previous bounce limits and
eight-sample final preset. The balanced default uses six samples.
Explicit `--samples` values on the runner remain honored.
The render uses a single Blender process by default.

Future final renders default to 720x1280 vertical. The measurements above remain 1080x1920 historical benchmarks.
