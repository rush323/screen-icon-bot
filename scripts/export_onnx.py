#!/usr/bin/env python3
"""Export ONNX from trained weights."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from model.export_onnx import export_yolo_to_onnx


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--weights", required=True, help="Path to best.pt")
    p.add_argument("--output", default="", help="Output .onnx path")
    p.add_argument("--imgsz", type=int, default=640)
    args = p.parse_args()

    weights = Path(args.weights)
    out = Path(args.output) if args.output else weights.with_suffix(".onnx")
    export_yolo_to_onnx(weights, out, imgsz=args.imgsz)
    print(f"Exported: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
