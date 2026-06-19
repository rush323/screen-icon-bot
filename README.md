# Screen Icon Bot

> **⚠️ LEGAL / ToS WARNING**
>
> This project demonstrates **screen-capture-only** automation for educational purposes.
> Using bots, macros, or automation in online games may violate **Terms of Service**, trigger **anti-cheat systems**, and result in **account bans** or legal action. Use only on applications you own or have explicit permission to automate. The authors accept **no liability** for misuse.

PC-based game icon detection (YOLOv8) with optional auto-click, FastAPI monitoring server, and Flutter mobile dashboard.

## Features

- Screen capture only (no memory reading / internal APIs)
- YOLOv8 training & real-time inference (`train.py`, `infer.py`)
- ONNX export & ONNX Runtime inference
- Safety: emergency stop (F12), misclick rollback (ESC / Alt+Left), rate limits
- FastAPI REST + WebSocket thumbnail stream
- Flutter Material 3 mobile monitor (dark mode)

## Project Structure

```
screen-icon-bot/
├── config/default.yaml       # Runtime configuration
├── data/
│   ├── dataset.yaml          # YOLO dataset config
│   └── samples/              # Sample images + COCO labels
├── docker/                   # Dockerfile & compose
├── mobile/                   # Flutter app
├── model/                    # Dataset utils, ONNX export
├── scripts/                  # Data collection, sample generation
├── server/                   # FastAPI + WebSocket
├── src/
│   ├── capture/              # MSS screen capture
│   ├── click/                # PyAutoGUI click executor
│   └── safety/               # Emergency stop & rollback
├── tests/
├── infer.py                  # Real-time inference loop
├── train.py                  # YOLOv8 training
└── requirements.txt
```

## Quick Start

### 1. Python environment

```bash
cd screen-icon-bot
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

### 2. Generate demo sample data

```bash
python scripts/generate_samples.py
```

### 3. Train (optional — downloads yolov8n.pt automatically)

```bash
python train.py --data data/dataset.yaml --epochs 10 --batch 8
python train.py --data data/dataset.yaml --export-onnx
```

### 4. Inference (dry-run — no clicks)

```bash
python infer.py --dry-run --show --max-frames 100
python infer.py --model runs/detect/train/weights/best.pt --dry-run
python infer.py --onnx runs/detect/train/weights/best.onnx --device cpu --dry-run
```

### 5. Start API server

```bash
python -m uvicorn server.main:app --host 0.0.0.0 --port 8000
```

### 6. Flutter mobile app

```bash
cd mobile
flutter pub get
flutter run
```

Set server URL to your PC LAN IP (e.g. `http://192.168.0.10:8000`) in Settings.

### 7. Docker

```bash
cd docker
docker compose up --build
```

## API Reference

### Authentication

All REST endpoints require header:

```
Authorization: Bearer dev-secret-token-change-me
```

WebSocket: `ws://HOST:8000/ws/monitor?token=YOUR_TOKEN`

### Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/status` | FPS, state, last action, log |
| POST | `/api/v1/command` | Remote control |
| WS | `/ws/monitor` | Real-time status + JPEG thumbnail (base64) |

### Command body examples

```json
{"action": "start"}
{"action": "stop"}
{"action": "pause"}
{"action": "click", "x": 320, "y": 180, "meta": {"source": "mobile", "confidence": 1.0}}
```

### WebSocket message example

```json
{
  "type": "status",
  "timestamp": 1710000000.123,
  "fps": 14.2,
  "state": "RUNNING",
  "last_action": {"action": "click", "x": 100, "y": 200, "confidence": 0.91},
  "model_confidence": 0.91,
  "thumbnail_b64": "<base64 JPEG>",
  "detections": []
}
```

## Configuration

Edit `config/default.yaml`:

- `capture.fps_target`: 15 (target 10–15+ FPS)
- `click.enabled`: `false` by default — set `true` only when ready
- `click.confidence_min`: 0.75 recommended
- `safety.emergency_stop_key`: F12

## ONNX Optimization

```bash
python scripts/export_onnx.py --weights runs/detect/train/weights/best.pt
```

CPU vs GPU (ONNX Runtime):

- CPU: `CPUExecutionProvider` (default on machines without CUDA)
- GPU: Install `onnxruntime-gpu`, auto-selected when available

Thread tuning (environment):

```bash
export OMP_NUM_THREADS=4
export ORT_INTRA_OP_NUM_THREADS=4
```

## Testing

```bash
python scripts/generate_samples.py
pytest -v
```

## Milestones

See [docs/MILESTONES.md](docs/MILESTONES.md) for week-by-week plan and checklists.

## Safety Mechanisms

1. **Emergency stop**: F12 hotkey or mobile `stop` command
2. **Confidence gate**: Clicks below threshold are blocked
3. **Duplicate suppression**: Same-area clicks within radius ignored
4. **Rate limit**: Max clicks per minute
5. **Misclick rollback**: ESC + Alt+Left heuristic, then pause
6. **PyAutoGUI failsafe**: Move mouse to corner to abort

## License

MIT — use responsibly.
