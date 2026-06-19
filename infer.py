#!/usr/bin/env python3
"""
Real-time screen capture -> detection -> optional auto-click pipeline.

Usage:
  python infer.py --dry-run                    # detection only, no clicks
  python infer.py --model runs/detect/train/weights/best.pt
  python infer.py --onnx runs/detect/train/weights/best.onnx --device cpu
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path
from typing import List, Optional

import cv2
import numpy as np
import yaml

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.capture.screen import CaptureConfig, ScreenCapture
from src.click.executor import ClickConfig, ClickExecutor
from src.safety.controller import BotState, SafetyController, SafetyConfig


def load_config(path: Path) -> dict:
    if path.exists():
        with open(path, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Real-time icon detection inference")
    p.add_argument("--config", type=str, default="config/default.yaml")
    p.add_argument("--model", type=str, default="", help="PyTorch .pt weights")
    p.add_argument("--onnx", type=str, default="", help="ONNX model path")
    p.add_argument("--device", type=str, default="cpu", help="cpu or cuda")
    p.add_argument("--dry-run", action="store_true", help="Disable actual clicks")
    p.add_argument("--show", action="store_true", help="Show debug window")
    p.add_argument("--max-frames", type=int, default=0, help="0 = infinite")
    return p.parse_args()


class DetectorBackend:
    def __init__(self, args: argparse.Namespace, cfg: dict):
        self.args = args
        model_cfg = cfg.get("model", {})
        self.conf = model_cfg.get("confidence_threshold", 0.75)
        self.iou = model_cfg.get("iou_threshold", 0.45)
        self.imgsz = model_cfg.get("input_size", 640)
        self._backend = None
        self._mode = "none"

        if args.onnx:
            from model.export_onnx import ONNXDetector

            self._backend = ONNXDetector(args.onnx, self.conf, self.iou)
            self._mode = "onnx"
        elif args.model:
            from ultralytics import YOLO

            self._backend = YOLO(args.model)
            self._mode = "yolo"
        else:
            logger.warning("No model specified; running capture-only demo")

    def predict(self, frame: np.ndarray) -> List[dict]:
        if self._backend is None:
            return []

        t0 = time.perf_counter()
        if self._mode == "onnx":
            dets = self._backend.predict(frame, self.imgsz)
        else:
            results = self._backend.predict(
                frame, imgsz=self.imgsz, conf=self.conf, iou=self.iou, verbose=False
            )
            dets = []
            for r in results:
                for box in r.boxes:
                    xyxy = box.xyxy[0].tolist()
                    x1, y1, x2, y2 = xyxy
                    dets.append(
                        {
                            "class_id": int(box.cls[0]),
                            "confidence": float(box.conf[0]),
                            "bbox": [x1, y1, x2 - x1, y2 - y1],
                            "center": [int((x1 + x2) / 2), int((y1 + y2) / 2)],
                        }
                    )
        latency_ms = (time.perf_counter() - t0) * 1000
        for d in dets:
            d["latency_ms"] = latency_ms
        return dets


def draw_detections(frame: np.ndarray, dets: List[dict]) -> np.ndarray:
    out = frame.copy()
    for d in dets:
        x, y, w, h = [int(v) for v in d["bbox"]]
        conf = d["confidence"]
        cv2.rectangle(out, (x, y), (x + w, y + h), (0, 255, 0), 2)
        cv2.putText(out, f"{conf:.2f}", (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
    return out


def main() -> int:
    args = parse_args()
    cfg = load_config(Path(args.config))

    cap_cfg = cfg.get("capture", {})
    capture = ScreenCapture(
        CaptureConfig(
            monitor_index=cap_cfg.get("monitor_index", 1),
            region=tuple(cap_cfg["region"]) if cap_cfg.get("region") else None,
            fps_target=cap_cfg.get("fps_target", 15),
        )
    )
    logger.info(capture.platform_hint())

    click_cfg = cfg.get("click", {})
    clicker = ClickExecutor(
        ClickConfig(
            cooldown_ms=click_cfg.get("cooldown_ms", 500),
            max_clicks_per_minute=click_cfg.get("max_clicks_per_minute", 30),
            duplicate_radius_px=click_cfg.get("duplicate_radius_px", 20),
            confidence_min=click_cfg.get("confidence_min", 0.75),
        )
    )

    safety_cfg = cfg.get("safety", {})
    safety = SafetyController(SafetyConfig(**{k: v for k, v in safety_cfg.items() if k != "emergency_stop_key"}))
    safety.start()

    detector = DetectorBackend(args, cfg)
    dry_run = args.dry_run or not click_cfg.get("enabled", False)

    frame_count = 0
    fps_window: List[float] = []

    try:
        while True:
            if args.max_frames and frame_count >= args.max_frames:
                break
            if safety.state == BotState.EMERGENCY_STOP:
                logger.warning("Emergency stop active; exiting loop")
                break

            t_loop = time.perf_counter()
            frame = capture.grab()
            dets = detector.predict(frame)

            if dets and safety.is_operational():
                best = max(dets, key=lambda d: d["confidence"])
                cx, cy = best["center"]
                ok, msg = clicker.click(cx, cy, best["confidence"], dry_run=dry_run)
                if ok:
                    safety.record_success()
                    logger.info("Click %s at (%d,%d) conf=%.2f", msg, cx, cy, best["confidence"])
                elif "confidence" in msg:
                    safety.handle_misclick(best["confidence"], clicker.config.confidence_min)
                    safety.record_failure(msg)

            if args.show:
                vis = draw_detections(frame, dets)
                cv2.imshow("infer", vis)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

            frame_count += 1
            elapsed = time.perf_counter() - t_loop
            fps_window.append(1.0 / max(elapsed, 1e-6))
            if len(fps_window) > 30:
                fps_window.pop(0)
            if frame_count % 30 == 0:
                avg_fps = sum(fps_window) / len(fps_window)
                logger.info("FPS: %.1f | detections: %d | state: %s", avg_fps, len(dets), safety.state.name)

    except KeyboardInterrupt:
        logger.info("Interrupted")
    finally:
        safety.shutdown()
        capture.close()
        cv2.destroyAllWindows()

    return 0


if __name__ == "__main__":
    sys.exit(main())
