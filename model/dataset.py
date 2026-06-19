"""Dataset utilities and COCO/VOC label helpers."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np


def load_coco_annotations(path: Path) -> Dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def coco_to_yolo_line(
    bbox: List[float], img_w: int, img_h: int, class_id: int
) -> str:
    """Convert COCO [x,y,w,h] to YOLO normalized format."""
    x, y, w, h = bbox
    cx = (x + w / 2) / img_w
    cy = (y + h / 2) / img_h
    nw = w / img_w
    nh = h / img_h
    return f"{class_id} {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}"


def export_coco_to_yolo(coco_path: Path, images_dir: Path, out_labels_dir: Path) -> int:
    """Export COCO JSON to YOLO txt labels. Returns label count."""
    coco = load_coco_annotations(coco_path)
    cat_map = {c["id"]: i for i, c in enumerate(coco.get("categories", []))}
    img_map = {img["id"]: img for img in coco.get("images", [])}
    anns_by_img: Dict[int, List] = {}
    for ann in coco.get("annotations", []):
        anns_by_img.setdefault(ann["image_id"], []).append(ann)

    out_labels_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for img_id, anns in anns_by_img.items():
        img_info = img_map.get(img_id)
        if not img_info:
            continue
        w, h = img_info["width"], img_info["height"]
        stem = Path(img_info["file_name"]).stem
        lines = []
        for ann in anns:
            cid = cat_map.get(ann["category_id"], 0)
            lines.append(coco_to_yolo_line(ann["bbox"], w, h, cid))
        (out_labels_dir / f"{stem}.txt").write_text("\n".join(lines), encoding="utf-8")
        count += len(lines)
    return count


def augment_image(
    image: np.ndarray,
    bboxes: Optional[List[Tuple[float, float, float, float]]] = None,
    *,
    hflip: bool = True,
    rotation_deg: float = 15,
    scale_range: Tuple[float, float] = (0.8, 1.2),
    brightness: float = 0.2,
) -> Tuple[np.ndarray, Optional[List[Tuple[float, float, float, float]]]]:
    """Simple augmentation pipeline for training previews."""
    h, w = image.shape[:2]
    out = image.copy()
    out_bboxes = list(bboxes) if bboxes else None

    if hflip and random.random() < 0.5:
        out = cv2.flip(out, 1)
        if out_bboxes:
            out_bboxes = [(w - x - bw, y, bw, bh) for x, y, bw, bh in out_bboxes]

    scale = random.uniform(*scale_range)
    if abs(scale - 1.0) > 0.01:
        nw, nh = int(w * scale), int(h * scale)
        out = cv2.resize(out, (nw, nh))
        if nw != w or nh != h:
            out = cv2.resize(out, (w, h))
        if out_bboxes:
            out_bboxes = [(x * scale, y * scale, bw * scale, bh * scale) for x, y, bw, bh in out_bboxes]

    if brightness > 0:
        delta = random.uniform(-brightness, brightness) * 255
        out = np.clip(out.astype(np.float32) + delta, 0, 255).astype(np.uint8)

    if rotation_deg > 0 and random.random() < 0.3:
        angle = random.uniform(-rotation_deg, rotation_deg)
        matrix = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
        out = cv2.warpAffine(out, matrix, (w, h))

    return out, out_bboxes
