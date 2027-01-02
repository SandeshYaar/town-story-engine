"""Validated raw PNG checkpoints for a single Blender segment."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import time
import uuid


def signature(bake, root, options, blender):
    h = hashlib.sha256()
    with Path(bake).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    h.update(json.dumps(options, sort_keys=True).encode())
    root = Path(root)
    # Renderer code affects output. Asset metadata avoids hashing large meshes.
    for p in (root / "bounce/run.py", root / "bounce/tools/frame_cache.py"):
        if p.exists():
            h.update(p.read_bytes())
    for folder in ("bounce/render", "blender", "rbx"):
        for p in sorted((root / folder).rglob("*.py")):
            h.update(str(p.relative_to(root)).encode())
            h.update(p.read_bytes())
    for p in sorted((root / "assets").rglob("*")):
        if p.is_file():
            st = p.stat()
            h.update(f"{p.relative_to(root)}:{st.st_size}:{st.st_mtime_ns}".encode())
    st = Path(blender).stat()
    h.update(f"{blender}:{st.st_size}:{st.st_mtime_ns}".encode())
    return h.hexdigest()


def valid_png(path, size):
    """Check PNG dimensions and chunk CRCs using bounded memory."""
    import zlib
    try:
        with Path(path).open("rb") as f:
            if f.read(8) != b"\x89PNG\r\n\x1a\n":
                return False
            first = True
            while True:
                header = f.read(8)
                if len(header) != 8:
                    return False
                length, kind = struct.unpack(">I4s", header)
                if first and (kind != b"IHDR" or length != 13):
                    return False
                crc = zlib.crc32(kind)
                remaining = length
                while remaining:
                    chunk = f.read(min(65536, remaining))
                    if not chunk:
                        return False
                    if first:
                        if len(chunk) < 8 or struct.unpack(">II", chunk[:8]) != tuple(size):
                            return False
                        first = False
                    crc = zlib.crc32(chunk, crc)
                    remaining -= len(chunk)
                expected = f.read(4)
                if len(expected) != 4 or (crc & 0xffffffff) != struct.unpack(">I", expected)[0]:
                    return False
                if kind == b"IEND":
                    return length == 0 and not f.read(1)
    except (OSError, ValueError, struct.error):
        return False


def missing_ranges(directory, count, size):
    start = None
    for i in range(1, count + 2):
        missing = i <= count and not valid_png(Path(directory) / f"{i:04d}.png", size)
        if missing and start is None:
            start = i
        if not missing and start is not None:
            yield start, i - 1
            start = None


def prepare(directory, manifest, key):
    directory, manifest = Path(directory), Path(manifest)
    previous = manifest.read_text() if manifest.exists() else ""
    if previous != key and directory.exists():
        directory.rename(directory.with_name(directory.name + "-old-" + uuid.uuid4().hex[:8]))
    directory.mkdir(parents=True, exist_ok=True)
    tmp = manifest.with_suffix(".tmp")
    tmp.write_text(key)
    os.replace(tmp, manifest)


def render_ranges(cmd, directory, count, size, log):
    ranges = list(missing_ranges(directory, count, size))
    print(f"CPU checkpoint: {count - sum(b-a+1 for a,b in ranges)}/{count} frames ready", flush=True)
    for a, b in ranges:
        print(f"Rendering frames {a}-{b}", flush=True)
        with Path(log).open("a", encoding="utf8") as f:
            result = subprocess.run(cmd + ["--frames", f"{a}-{b}"], stdout=f, stderr=subprocess.STDOUT)
        if result.returncode:
            raise RuntimeError(f"Blender exited {result.returncode}; see {log}")
        bad = [i for i in range(a, b + 1) if not valid_png(Path(directory) / f"{i:04d}.png", size)]
        if bad:
            raise RuntimeError(f"Incomplete frames starting at {bad[0]}; rerun to resume. See {log}")
