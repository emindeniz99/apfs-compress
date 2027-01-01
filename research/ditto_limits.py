#!/usr/bin/env python3
"""Which files `ditto --hfsCompression` leaves plain: by size, by how well they shrink, by suffix.

    uv run python research/ditto_limits.py

Makes files in a temporary directory (on APFS), copies them with ditto and prints the decmpfs
type and the allocated size of each copy. It needs about 2 GiB free: ditto writes the sparse
files it leaves plain in full.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

from apfs_compress import verify

SUFFIXES = (
    "txt png PNG jpg jpeg gif webp heic tif tga svg pdf mp3 m4a aac wav mp4 m4v mov avi mkv "
    "zip gz tgz bz2 xz zst 7z rar jar apk aar dmg pkg ipa woff2 docx"
).split()


def mixed(percent_random: int) -> bytes:
    """1 MiB in which every 4 KiB starts with random bytes and ends with zeros."""
    return b"".join(os.urandom(4096 * percent_random // 100).ljust(4096, b"\0") for _ in range(256))


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp, "src"), Path(tmp, "dst")
        src.mkdir()
        for size in (1000, 4096, 16384, 16385, 65536):
            (src / f"size-{size:09}").write_bytes(b"a" * size)
        for size in ((512 << 20) - 1, 512 << 20, (512 << 20) + 1):
            with open(src / f"size-{size:09}", "wb") as f:
                f.truncate(size)
        for percent in (100, 90, 85, 82, 80, 79, 78, 77, 75, 70, 50):
            (src / f"random-{percent:03}%").write_bytes(mixed(percent))
        for i, suffix in enumerate(SUFFIXES):
            (src / f"suffix-{i:02}.{suffix}").write_bytes(b"a" * 100_000)
        subprocess.run(["ditto", "--noclone", "--hfsCompression", str(src), str(dst)], check=True)
        for p in sorted(dst.iterdir()):
            s, t = p.stat(), verify.compression_type(str(p))
            kind = "plain" if t is None else verify.TYPE_NAMES.get(t, str(t))
            print(f"{p.name:16} {s.st_size:>10} bytes, allocated {s.st_blocks * 512:>10}  {kind}")


if __name__ == "__main__":
    main()
