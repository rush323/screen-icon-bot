#!/usr/bin/env python3
"""
Train YOLOv8 object detector for game icon recognition.

Usage:
  python train.py --data data/dataset.yaml --epochs 50
  python train.py --data data/dataset.yaml --model yolov8n.pt --export-onnx
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Train icon detection model")
    p.add_argument("--data", type=str, default="data/dataset.yaml", help="YOLO dataset yaml")
    p.add_argument("--model", type=str, default="yolov8n.pt", help="Base model weights")
    p.add_argument("--epochs", type=int, default=50)
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--device", type=str, default="", help="cuda device or cpu")
    p.add_argument("--project", type=str, default="runs/detect")
    p.add_argument("--name", type=str, default="train")
    p.add_argument("--export-onnx", action="store_true", help="Export best weights to ONNX")
    p.add_argument("--workers", type=int, default=4)
    return p.parse_args()


def main() -> int:
    args = parse_args()

    try:
        from ultralytics import YOLO
    except ImportError:
        logger.error("Install ultralytics: pip install ultralytics")
        return 1

    data_path = Path(args.data)
    if not data_path.exists():
        logger.error("Dataset config not found: %s", data_path)
        logger.info("Create data/dataset.yaml and place images in data/samples/images/")
        return 1

    logger.info("Loading model: %s", args.model)
    model = YOLO(args.model)

    results = model.train(
        data=str(data_path),
        epochs=args.epochs,
        batch=args.batch,
        imgsz=args.imgsz,
        device=args.device or None,
        project=args.project,
        name=args.name,
        workers=args.workers,
        patience=10,
        save=True,
        plots=True,
    )

    metrics = {}
    if hasattr(results, "results_dict"):
        metrics = results.results_dict
    elif hasattr(model, "metrics"):
        metrics = getattr(model, "metrics", {})

    out_dir = Path(args.project) / args.name
    metrics_path = out_dir / "metrics_summary.json"
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(metrics, indent=2, default=str), encoding="utf-8")
    logger.info("Training complete. Weights: %s/weights/best.pt", out_dir)

    if args.export_onnx:
        best = out_dir / "weights" / "best.pt"
        if best.exists():
            from model.export_onnx import export_yolo_to_onnx

            onnx_out = out_dir / "weights" / "best.onnx"
            export_yolo_to_onnx(best, onnx_out, imgsz=args.imgsz)
        else:
            logger.warning("best.pt not found; skip ONNX export")

    return 0


if __name__ == "__main__":
    sys.exit(main())
