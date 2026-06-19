#!/usr/bin/env python3
"""Collect labeled screenshots for training (interactive)."""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.capture.screen import CaptureConfig, ScreenCapture


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Collect screenshot samples")
    p.add_argument("--out", type=str, default="data/samples/images")
    p.add_argument("--count", type=int, default=10)
    p.add_argument("--interval", type=float, default=2.0)
    return p.parse_args()


def main() -> int:
    args = parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    capture = ScreenCapture(CaptureConfig(fps_target=1.0 / args.interval))
    manifest = {"images": [], "collected_at": datetime.now(timezone.utc).isoformat()}

    print("Press Ctrl+C to stop early.")
    try:
        for i in range(args.count):
            frame = capture.grab()
            name = f"sample_{int(time.time())}_{i:03d}.png"
            path = out_dir / name
            cv2.imwrite(str(path), frame)
            h, w = frame.shape[:2]
            manifest["images"].append({"file_name": name, "width": w, "height": h})
            print(f"Saved {path}")
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        capture.close()

    (out_dir.parent / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(f"Collected {len(manifest['images'])} images.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
