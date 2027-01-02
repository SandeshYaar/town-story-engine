"""Conservative local CPU rendering defaults shared by the render entry points."""
import ctypes
import os


def available_gib():
    if os.name == "nt":
        class Status(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                (n, ctypes.c_ulonglong) for n in ("total_phys", "avail_phys", "total_page",
                    "avail_page", "total_virtual", "avail_virtual", "avail_extended")]
        s = Status()
        s.length = ctypes.sizeof(s)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)):
            return s.avail_phys / 2**30
    try:
        return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2**30
    except (AttributeError, ValueError, OSError):
        return 4.0


def cpu_threads():
    logical = os.cpu_count() or 2
    free = available_gib()
    default = 2 if free < 3 else 4 if free < 8 else 6
    try:
        requested = int(os.environ.get("TOWN_CPU_THREADS", default))
    except ValueError:
        requested = default
    return max(1, min(requested, logical, 8))


def configure(scene, samples):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    profile = os.environ.get("TOWN_CPU_PROFILE", "balanced")
    if profile not in ("balanced", "baseline"):
        raise ValueError("TOWN_CPU_PROFILE must be balanced or baseline")
    scene.cycles.samples = max(1, min(int(samples), 6) if profile == "balanced" else int(samples))
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = False
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.08
    scene.cycles.texture_limit_render = "1024"
    scene.cycles.max_bounces = 3 if profile == "balanced" else 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 1 if profile == "balanced" else 2
    scene.cycles.transmission_bounces = 1 if profile == "balanced" else 2
    scene.cycles.transparent_max_bounces = 4
    scene.render.threads_mode = "FIXED"
    scene.render.threads = cpu_threads()
    scene.render.use_persistent_data = False
