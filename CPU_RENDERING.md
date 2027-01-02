# Windows CPU rendering

Install Blender 4.3 or a compatible newer version from https://www.blender.org/download/ .
Extract the Windows ZIP or use the installer. Set `BLENDER` to the full path
to blender.exe if it is not in a standard install folder. Install FFmpeg and
ffprobe on PATH, then run `python -m pip install -r requirements.txt`.

From the repository root:

```powershell
python generate_town.py bell_story --render preview --jobs 1 --target 50
python make_video.py final bell_story --jobs 1
```

The first command creates a new clip and renders a 360x640 preview. The second
renders 720x1280 to `bounce/clips/bell_story/out.mp4`. Final CPU rendering
can take many hours. Keep the laptop plugged in and allow sufficient disk space
for intermediate PNGs. Use a different name for each new story.

Cycles runs on CPU with denoising, limited bounces and one Blender process.
Threads are selected from available RAM and capped at eight. Set
`$env:TOWN_CPU_THREADS = "4"` to override the automatic selection.
The generator enables procedural town geometry. Set `$env:TOWN_GEOMETRY = "1"`
when invoking make_video.py separately to enable the same geometry.

Windows narration defaults to the installed local Windows speech voice.
Caption timings use a weighted approximation for this voice. Existing
vo_raw.wav recordings are reused. The original online voice providers remain
available via `TOWN_VOICE_PROVIDER` set to a non-local value. Leave this unset
for local operation. No cloud rendering is required.

Preview and check audio alignment and framing before starting the final render.
Blender must be installed locally. Missing executables or Python packages
produce an error before or during the pipeline.
