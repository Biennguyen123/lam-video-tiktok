#!/usr/bin/env python3
"""
Safely merge valid (X-1.mp4 + X-2.mp4) video pairs from Bot Tele into finished ~30s TikTok clips.
Never misaligns pairs: incomplete pairs are skipped with clear warnings.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any


PAIR_RE = re.compile(r"^(\d+)-([12])\.mp4$", re.IGNORECASE)


def slugify_vi(text: str) -> str:
    """Create a clean ASCII-safe filename slug."""
    cleaned = re.sub(r"[^a-zA-Z0-9\s_-]+", "", text or "SanPham")
    cleaned = re.sub(r"\s+", "_", cleaned.strip())
    return cleaned[:40] or "SanPham"


def scan_pairs(video_dir: Path, min_bytes: int) -> tuple[dict[int, dict[int, Path]], list[int]]:
    """Scan video_dir for X-1.mp4 and X-2.mp4 files meeting min_bytes."""
    pairs: dict[int, dict[int, Path]] = {}
    for p in sorted(video_dir.iterdir()):
        if not p.is_file():
            continue
        m = PAIR_RE.match(p.name)
        if not m:
            continue
        pair_num = int(m.group(1))
        part_num = int(m.group(2))
        if p.stat().st_size >= min_bytes:
            pairs.setdefault(pair_num, {})[part_num] = p

    complete = [n for n in sorted(pairs) if 1 in pairs[n] and 2 in pairs[n]]
    return pairs, complete


def concat_pair(p1: Path, p2: Path, out_path: Path, min_bytes: int = 100_000) -> str:
    """Concatenate p1 + p2 with ffmpeg stream-copy first, falling back to clean re-encode if needed."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as tf:
        tf.write(f"file '{p1.resolve().as_posix()}'\n")
        tf.write(f"file '{p2.resolve().as_posix()}'\n")
        list_path = Path(tf.name)

    try:
        cmd_copy = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_path), "-c", "copy", str(out_path)]
        res = subprocess.run(cmd_copy, capture_output=True, text=True, check=False)
        if res.returncode == 0 and out_path.is_file() and out_path.stat().st_size >= min_bytes:
            return "stream_copy"

        # Fallback: re-encode if two parts have slightly different stream parameters
        cmd_re = [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_path),
            "-c:v", "libx264", "-preset", "fast", "-crf", "20",
            "-c:a", "aac", "-b:a", "128k",
            str(out_path),
        ]
        res2 = subprocess.run(cmd_re, capture_output=True, text=True, check=False)
        if res2.returncode == 0 and out_path.is_file():
            return "reencode"
        raise RuntimeError(res2.stderr[-400:] if res2.stderr else "ffmpeg concat failed")
    finally:
        list_path.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge complete (X-1 + X-2) video pairs cleanly.")
    parser.add_argument("--video-dir", required=True, help="Directory containing X-1.mp4, X-2.mp4.")
    parser.add_argument("--out-dir", default="", help="Output directory (defaults to <video-dir>/THANH_PHAM).")
    parser.add_argument("--folder", default="00", help="Folder number label for output filename.")
    parser.add_argument("--product", default="SanPham", help="Product name for output filename.")
    parser.add_argument("--results", default="", help="Optional folderXX_results.json to limit to pairs from this batch.")
    parser.add_argument("--min-bytes", type=int, default=100_000, help="Minimum valid mp4 size.")
    args = parser.parse_args()

    video_dir = Path(args.video_dir).resolve()
    if not video_dir.is_dir():
        raise SystemExit(f"Video directory not found: {video_dir}")

    out_dir = Path(args.out_dir).resolve() if args.out_dir else (video_dir / "THANH_PHAM")
    pairs, complete = scan_pairs(video_dir, args.min_bytes)

    allowed_pairs: set[int] | None = None
    if args.results and Path(args.results).is_file():
        res_items = json.loads(Path(args.results).read_text(encoding="utf-8-sig"))
        allowed_pairs = {int(item["pair"]) for item in res_items if "pair" in item}

    slug = slugify_vi(args.product)
    folder_pad = args.folder.zfill(2)
    merged: list[dict[str, Any]] = []
    skipped_incomplete: list[int] = []

    for pair_num in sorted(pairs):
        if allowed_pairs is not None and pair_num not in allowed_pairs:
            continue
        if pair_num not in complete:
            skipped_incomplete.append(pair_num)
            print(f"[SKIP] Cap {pair_num}: Thieu 1 trong 2 file ({pair_num}-1.mp4 hoac {pair_num}-2.mp4).")
            continue

        out_name = f"Folder{folder_pad}_{slug}_Cap{pair_num:02d}.mp4"
        out_path = out_dir / out_name
        if out_path.is_file() and out_path.stat().st_size > args.min_bytes:
            print(f"[EXISTS] {out_name}")
            continue

        mode = concat_pair(pairs[pair_num][1], pairs[pair_num][2], out_path, min_bytes=args.min_bytes)
        mb = out_path.stat().st_size / (1024 * 1024)
        print(f"[OK:{mode}] {pair_num}-1 + {pair_num}-2 -> {out_name} ({mb:.2f} MB)")
        merged.append({"pair": pair_num, "output": str(out_path), "mode": mode, "size_mb": round(mb, 2)})

    print(f"\nTONG KET GHEP CAP: Da ghep moi {len(merged)} video | Bo qua cap thieu: {skipped_incomplete} | Thu muc: {out_dir}")


if __name__ == "__main__":
    main()
