# Development Milestones

## Overview

| Week | Milestone | Est. Time | Deliverables |
|------|-----------|-----------|--------------|
| 1 | Data collection + scaffold | 8–12 h | `scripts/collect_data.py`, folder structure, sample COCO labels |
| 2 | Model training | 10–16 h | `train.py`, initial `best.pt`, metrics |
| 3 | Inference + auto-click | 12–18 h | `infer.py`, safety module, 10–15 FPS target |
| 4 | FastAPI + Flutter UI | 14–20 h | REST/WS server, mobile dashboard |

---

## Week 1: Data Collection + Scaffold

**Goals:** Capture labeled screenshots; validate dataset format.

**Tasks:**
- [ ] Run `python scripts/collect_data.py --count 50`
- [ ] Label icons (LabelImg, CVAT, or Roboflow) → export YOLO or COCO
- [ ] Place images in `data/samples/images/`, labels in `data/samples/labels/`
- [ ] Update `data/dataset.yaml` class names

**Test checklist:**
- [ ] At least 50 annotated images per class
- [ ] COCO JSON validates (`data/samples/annotations_coco.json`)
- [ ] `python scripts/generate_samples.py` runs without error

**Your input needed:**
- Upload real game screenshots to `data/samples/images/`
- Define target icon classes in `config/default.yaml`

---

## Week 2: Model Training

**Goals:** Train YOLOv8n; achieve usable mAP on validation set.

**Tasks:**
- [ ] `python train.py --data data/dataset.yaml --epochs 50`
- [ ] Review `runs/detect/train/` plots and `metrics_summary.json`
- [ ] Export ONNX: `python train.py --export-onnx`

**Test checklist:**
- [ ] mAP@50 > 0.7 on validation (adjust based on data quality)
- [ ] No severe overfitting (train vs val loss)
- [ ] `best.onnx` loads in ONNX Runtime

**Your input needed:**
- GPU availability (CUDA) or accept longer CPU training
- Adjust `--batch` if OOM errors occur

---

## Week 3: Inference + Auto-Click

**Goals:** End-to-end capture → detect → click under 200 ms latency.

**Tasks:**
- [ ] `python infer.py --dry-run --show` — verify boxes align
- [ ] Tune `confidence_min`, `cooldown_ms` in config
- [ ] Test safety: F12 stop, misclick rollback
- [ ] Enable clicks only after validation: `click.enabled: true`

**Test checklist:**
- [ ] Sustained 10–15+ FPS on target hardware
- [ ] Latency (capture + infer) < 200 ms with ONNX on GPU
- [ ] Duplicate clicks suppressed
- [ ] Emergency stop works within 1 frame

**Your input needed:**
- Target monitor index / capture region
- Desired FPS vs accuracy tradeoff

---

## Week 4: FastAPI + Flutter

**Goals:** Mobile monitoring and remote control on LAN.

**Tasks:**
- [ ] Start server: `uvicorn server.main:app --host 0.0.0.0 --port 8000`
- [ ] Configure Flutter app with PC LAN IP + token
- [ ] Verify WebSocket thumbnail stream
- [ ] Test remote start/stop/click from phone

**Test checklist:**
- [ ] `/api/v1/status` returns 200 with valid token
- [ ] WebSocket reconnects after network drop
- [ ] Thumbnail updates at ~10 FPS
- [ ] Unauthorized requests return 401

**Your input needed:**
- PC firewall rule for port 8000
- TLS reverse proxy (nginx/caddy) if exposing beyond LAN

---

## Performance Targets

| Metric | Target |
|--------|--------|
| End-to-end latency | ≤ 200 ms |
| Processing FPS | ≥ 10–15 |
| Click confidence threshold | ≥ 0.75 |
| WS thumbnail width | 320 px (configurable) |
