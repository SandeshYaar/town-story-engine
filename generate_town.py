"""Generate a staged town story and run the existing render pipeline."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Each shot uses an existing set and animation supported by plan_story.
BEATS = [
    ("At school, {hero} found a {object} that could rewind any sound. One click sent the morning bell backward.", "school_front", "shock"),
    ("He tried it beside the busy entrance, where everyone was talking about the science fair.", "school_front", "look"),
    ("Suddenly the bell rang twice, even though the office was still locked and nobody was there.", "school_hall", "shock"),
    ("His friend {friend} pointed toward the empty classroom. The strange noise seemed to be coming from inside.", "school_hall", "point"),
    ("They hurried down the hallway together, following a trail of whispers that kept repeating their own words.", "school_hall", "walk"),
    ("The little device began replaying every whisper in the hall, louder and louder with each passing second.", "school_hall", "shock"),
    ("They wrapped it in a jacket, but that only made the noise sound like a giant talking through a door.", "school_hall", "look"),
    ("Then {hero} remembered the tiny button on its side. Maybe the button could erase the last sound.", "school_hall", "point"),
    ("He pressed it once. The hallway went quiet, and both friends waited for the next bell to ring.", "school_hall", "nod"),
    ("Outside, they laughed when the morning bell rang normally. This time, {hero} decided to leave the buttons alone.", "school_front", "wave"),
]


def make_plan(hero="Leo", friend="Mia", obj="pocket recorder"):
    for value in (hero, friend, obj):
        if not value.strip() or len(value) > 60:
            raise ValueError("Names and object must contain 1–60 characters")
    beats = []
    for i, (line, location, action) in enumerate(BEATS):
        place = {"hero": [-4, 0.5, 0], "friend": [3.5, 0.5, 0]}
        acts = [{"who": "hero", "do": "look", "at": 0}]
        if i == 0:
            acts += [{"who": "hero", "do": "run", "to": [0, 0.5], "at": 0},
                     {"who": "hero", "do": "shock", "at": 0.6},
                     {"who": "hero", "do": "turn", "yaw": 0, "at": 1.3}]
        elif action == "walk":
            acts += [{"who": "hero", "do": "walk", "to": [0, 0.5], "at": 0.4},
                     {"who": "hero", "do": "turn", "yaw": 0, "at": 2.5}]
        elif action == "point":
            acts += [{"who": "friend", "do": "point", "xy": [-2, 0.5], "at": 0.5}]
        else:
            acts += [{"who": "hero", "do": action, "at": 0.5}]
        if i == 9:
            acts += [{"who": "hero", "do": "face", "face": "happy", "at": 0}]
        beats.append({"text": line.format(hero=hero, friend=friend, object=obj),
                      "set": location, "place": place, "do": acts, "life": [0, 0],
                      "shots": [
                          {"at": 0, "on": ["hero", "friend"], "size": "medium",
                           "height": "chest", "az": 0, "world_az": True, "move": "push"},
                          {"at": 1.8, "on": "hero", "size": "medium",
                           "height": "chest", "az": 0, "world_az": True, "move": "push"},
                          {"at": 3.6, "on": "hero" if i % 2 == 0 else "friend",
                           "size": "close", "height": "chest", "az": 15 if i % 2 else -15,
                           "world_az": True, "move": "push"}]})
    return {"geometry": "town", "cast": {"hero": "red", "friend": "mia"}, "beats": beats}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--hero", default="Leo")
    ap.add_argument("--friend", default="Mia")
    ap.add_argument("--object", default="pocket recorder")
    ap.add_argument("--render", choices=["preview", "final"])
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--target", type=float, default=50)
    a = ap.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", a.name):
        ap.error("Name must contain only letters, numbers, underscores or hyphens")
    if a.jobs != 1:
        ap.error("CPU rendering supports one segment at a time; use --jobs 1")
    if a.jobs < 1 or a.target <= 0:
        ap.error("Jobs and target must be positive")
    os.environ["TOWN_GEOMETRY"] = "1"
    if a.render:
        from settings import blender_exe
        blender_exe()
        for exe in ("ffmpeg", "ffprobe"):
            if not shutil.which(exe):
                ap.error(exe + " is missing from PATH")
    plan = make_plan(a.hero, a.friend, a.object)
    dest = ROOT / "bounce" / "clips" / a.name
    if dest.exists():
        ap.error("Clip already exists; choose a new name")
    subprocess.run([sys.executable, str(ROOT / "make_video.py"), "new", a.name], check=True, cwd=ROOT)
    (dest / "plan.json").write_text(json.dumps(plan, indent=2), encoding="utf8")
    (dest / "script.txt").write_text(" ".join(b["text"] for b in plan["beats"]), encoding="utf8")
    print("Staged", dest, flush=True)
    if a.render:
        if not shutil.which("ffmpeg"):
            ap.error("ffmpeg is required for rendering")
        for command in (["voice", a.name, "--target", str(a.target)],
                        ["check", a.name], [a.render, a.name, "--jobs", str(a.jobs)]):
            subprocess.run([sys.executable, str(ROOT / "make_video.py"), *command], check=True, cwd=ROOT)


if __name__ == "__main__":
    main()
