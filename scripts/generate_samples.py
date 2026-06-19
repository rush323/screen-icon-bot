#!/usr/bin/env python3
"""Generate synthetic sample images for demo/testing."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np


def main() -> None:
    img_dir = Path("data/samples/images")
    lbl_dir = Path("data/samples/labels")
    img_dir.mkdir(parents=True, exist_ok=True)
    lbl_dir.mkdir(parents=True, exist_ok=True)

    coco = {
        "info": {"description": "Sample icon dataset"},
        "categories": [{"id": 1, "name": "game_icon"}],
        "images": [],
        "annotations": [],
    }
    ann_id = 1

    for i in range(10):
        w, h = 640, 360
        img = np.random.randint(30, 80, (h, w, 3), dtype=np.uint8)
        # Draw fake icon
        x, y, bw, bh = 100 + i * 20, 80 + i * 5, 64, 64
        cv2.rectangle(img, (x, y), (x + bw, y + bh), (0, 200, 255), -1)
        cv2.putText(img, "ICON", (x + 8, y + 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)

        fname = f"sample_{i:03d}.png"
        cv2.imwrite(str(img_dir / fname), img)

        # YOLO label
        cx = (x + bw / 2) / w
        cy = (y + bh / 2) / h
        nw, nh = bw / w, bh / h
        (lbl_dir / f"sample_{i:03d}.txt").write_text(
            f"0 {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}", encoding="utf-8"
        )

        coco["images"].append({"id": i + 1, "file_name": fname, "width": w, "height": h})
        coco["annotations"].append(
            {"id": ann_id, "image_id": i + 1, "category_id": 1, "bbox": [x, y, bw, bh], "area": bw * bh}
        )
        ann_id += 1

    (Path("data/samples") / "annotations_coco.json").write_text(
        json.dumps(coco, indent=2), encoding="utf-8"
    )
    print("Generated 10 sample images + COCO annotations")


if __name__ == "__main__":
    main()
