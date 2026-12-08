"""Video helpers: GPU (NVENC) encoding with a CPU fallback, frame-range chunks, joining chunks.

    python -m rvbuild.video concat OUT PART1 PART2 ...     (used by rebuild.py)
"""
import functools
import os
import subprocess
import sys
import tempfile

CHUNKS = 4                     # a long video is rendered as this many frame ranges in parallel


def ffmpeg_exe():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


@functools.lru_cache(maxsize=1)
def has_nvenc():
    """True when the bundled ffmpeg lists h264_nvenc and a one-frame test encode works on this GPU."""
    try:
        enc = subprocess.run([ffmpeg_exe(), "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
        if "h264_nvenc" not in enc:
            return False
        r = subprocess.run([ffmpeg_exe(), "-loglevel", "error", "-f", "lavfi", "-i", "color=size=256x256:rate=30",
                            "-frames:v", "1", "-c:v", "h264_nvenc", "-f", "null", "-"], capture_output=True)
        return r.returncode == 0
    except OSError:
        return False


def encoder_args():
    """ffmpeg output options for an H.264 file (yuv420p, so every player opens it)."""
    if has_nvenc():
        return ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "20", "-pix_fmt", "yuv420p"]
    return ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p"]


def movie_kwargs():
    """Keyword arguments for imageio.get_writer / pyvista Plotter.open_movie."""
    if has_nvenc():
        return {"codec": "h264_nvenc", "quality": None, "pixelformat": "yuv420p",
                "ffmpeg_params": ["-preset", "p5", "-cq", "20", "-movflags", "+faststart"]}
    return {"codec": "libx264", "quality": 8, "pixelformat": "yuv420p", "ffmpeg_params": ["-movflags", "+faststart"]}


def encoder_name():
    return "h264_nvenc (GPU)" if has_nvenc() else "libx264 (CPU)"


class Chunk:
    """--chunk I/K: render only the I-th of K equal frame ranges (0-based). None renders everything."""

    def __init__(self, lo, hi):
        self.lo, self.hi = lo, hi

    @classmethod
    def parse(cls, arg, total):
        if not arg:
            return cls(0, total)
        i, k = (int(v) for v in arg.split("/"))
        return cls(total * i // k, total * (i + 1) // k)

    def want(self, frame):
        return self.lo <= frame < self.hi


def chunk_path(out, i):
    d, name = os.path.split(out)
    stem, ext = os.path.splitext(name)
    return os.path.join(d, "_chunks", f"{stem}.part{i}{ext}")


def concat(parts, out):
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        for p in parts:
            f.write("file '" + os.path.abspath(p).replace("\\", "/").replace("'", r"'\''") + "'\n")
        listing = f.name
    try:
        subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", listing,
                        "-c", "copy", "-movflags", "+faststart", out], check=True)
    finally:
        os.remove(listing)


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "concat":
        concat(sys.argv[3:], sys.argv[2])
        print("wrote", sys.argv[2])
    else:
        sys.exit(__doc__)
