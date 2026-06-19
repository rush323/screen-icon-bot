"""ONNX export and ONNX Runtime inference helpers."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)


def export_yolo_to_onnx(
    weights_path: str | Path,
    output_path: str | Path,
    imgsz: int = 640,
    simplify: bool = True,
) -> Path:
    """Export YOLOv8 weights to ONNX."""
    from ultralytics import YOLO

    model = YOLO(str(weights_path))
    out = model.export(format="onnx", imgsz=imgsz, simplify=simplify)
    out_path = Path(out)
    target = Path(output_path)
    if out_path != target:
        target.write_bytes(out_path.read_bytes())
    logger.info("Exported ONNX -> %s", target)
    return target


class ONNXDetector:
    """Lightweight ONNX Runtime detector."""

    def __init__(
        self,
        onnx_path: str | Path,
        conf_threshold: float = 0.75,
        iou_threshold: float = 0.45,
        providers: Optional[List[str]] = None,
    ):
        import onnxruntime as ort

        if providers is None:
            available = ort.get_available_providers()
            if "CUDAExecutionProvider" in available:
                providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
            else:
                providers = ["CPUExecutionProvider"]

        self.session = ort.InferenceSession(str(onnx_path), providers=providers)
        self.input_name = self.session.get_inputs()[0].name
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.providers = providers

    def preprocess(self, frame: np.ndarray, size: int = 640) -> Tuple[np.ndarray, float, float]:
        import cv2

        h, w = frame.shape[:2]
        scale = min(size / w, size / h)
        nw, nh = int(w * scale), int(h * scale)
        resized = cv2.resize(frame, (nw, nh))
        canvas = np.zeros((size, size, 3), dtype=np.uint8)
        canvas[:nh, :nw] = resized
        blob = canvas.transpose(2, 0, 1)[None].astype(np.float32) / 255.0
        return blob, scale, scale

    def predict(self, frame: np.ndarray, size: int = 640) -> List[dict]:
        blob, sx, sy = self.preprocess(frame, size)
        outputs = self.session.run(None, {self.input_name: blob})
        return self._parse_yolo_output(outputs[0], frame.shape, sx, sy)

    def _parse_yolo_output(
        self, output: np.ndarray, shape: tuple, sx: float, sy: float
    ) -> List[dict]:
        """Parse YOLOv8 ONNX output [1, 4+nc, N] transposed."""
        if output.ndim == 3:
            preds = output[0].T  # [N, 4+nc]
        else:
            preds = output

        results = []
        for row in preds:
            if row.shape[0] < 5:
                continue
            x, y, w, h = row[:4]
            scores = row[4:]
            cls_id = int(np.argmax(scores))
            conf = float(scores[cls_id])
            if conf < self.conf_threshold:
                continue
            cx = x / sx
            cy = y / sy
            bw = w / sx
            bh = h / sy
            results.append(
                {
                    "class_id": cls_id,
                    "confidence": conf,
                    "bbox": [cx - bw / 2, cy - bh / 2, bw, bh],
                    "center": [int(cx), int(cy)],
                }
            )
        return self._nms(results)

    def _nms(self, boxes: List[dict]) -> List[dict]:
        if not boxes:
            return []
        boxes = sorted(boxes, key=lambda b: b["confidence"], reverse=True)
        kept = []
        while boxes:
            best = boxes.pop(0)
            kept.append(best)
            boxes = [b for b in boxes if self._iou(best, b) < self.iou_threshold]
        return kept

    @staticmethod
    def _iou(a: dict, b: dict) -> float:
        ax1, ay1, aw, ah = a["bbox"]
        bx1, by1, bw, bh = b["bbox"]
        ax2, ay2 = ax1 + aw, ay1 + ah
        bx2, by2 = bx1 + bw, by1 + bh
        ix1, iy1 = max(ax1, bx1), max(ay1, by1)
        ix2, iy2 = min(ax2, bx2), min(ay2, by2)
        inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
        union = aw * ah + bw * bh - inter + 1e-6
        return inter / union
