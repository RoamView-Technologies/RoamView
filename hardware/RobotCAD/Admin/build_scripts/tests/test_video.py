import subprocess

import imageio.v2 as imageio
import pytest

import rv_sw
from rvbuild import video
from rvbuild.table import build_steps
from rvbuild.video import Chunk, concat, encoder_args, ffmpeg_exe, movie_kwargs


def test_encoder_args_fallback(monkeypatch):
    monkeypatch.setattr(video, "has_nvenc", lambda: False)
    assert "libx264" in encoder_args()
    assert movie_kwargs()["codec"] == "libx264"


def test_encoder_args_nvenc(monkeypatch):
    monkeypatch.setattr(video, "has_nvenc", lambda: True)
    assert "h264_nvenc" in encoder_args()
    kw = movie_kwargs()
    assert kw["codec"] == "h264_nvenc" and kw["quality"] is None


def _clip(path, n):
    subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc=size=320x240:rate=30",
                    "-frames:v", str(n), "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)


def test_concat_joins_chunks(tmp_path):
    a, b, out = tmp_path / "a.mp4", tmp_path / "b.mp4", tmp_path / "out.mp4"
    _clip(a, 10)
    _clip(b, 10)
    concat([str(a), str(b)], str(out))
    assert imageio.get_reader(str(out)).count_frames() == 20


@pytest.mark.parametrize("total, k", [(1001, 4), (10, 3), (3, 4)])
def test_chunk_ranges_cover_all_frames(total, k):
    seen = []
    for i in range(k):
        c = Chunk.parse(f"{i}/{k}", total)
        seen += [f for f in range(total) if c.want(f)]
    assert seen == list(range(total))


def test_no_chunk_wants_everything():
    c = Chunk.parse(None, 50)
    assert all(c.want(f) for f in range(50))


def test_media_steps_are_chunked_with_concat():
    s = build_steps(rv_sw.ROOT)
    for name in ("bay", "drive", "assembly_video", "dock_video"):
        chunks = [sid for sid in s if sid.startswith(f"media:{name}#")]
        assert len(chunks) == video.CHUNKS
        assert set(chunks) <= set(s[f"media:{name}"].deps)
        args = s[chunks[0]].action[2]
        assert "--chunk" in args and "0/%d" % video.CHUNKS in args
    assert "dock" in s["media:dock_video#0"].tags
