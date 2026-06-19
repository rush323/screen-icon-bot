"""
FastAPI bridge server: REST commands + WebSocket monitor stream.

JSON message spec (WebSocket /ws/monitor):
{
  "type": "status",
  "timestamp": 1710000000.123,
  "fps": 14.2,
  "state": "RUNNING",
  "last_action": {"action": "click", "x": 100, "y": 200, "confidence": 0.91},
  "model_confidence": 0.91,
  "thumbnail_b64": "<base64 JPEG>",
  "detections": [{"class_id": 0, "confidence": 0.91, "center": [100, 200]}]
}

POST /api/v1/command body:
{"action": "click", "x": 123, "y": 456, "meta": {"source": "mobile"}}
{"action": "start"} | {"action": "stop"} | {"action": "pause"} | {"action": "resume"}
"""

from __future__ import annotations

import asyncio
import base64
import logging
import os
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

import cv2
import numpy as np
import yaml
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from server.auth import verify_token
from server.websocket_manager import ConnectionManager
from src.capture.screen import CaptureConfig, ScreenCapture
from src.click.executor import ClickConfig, ClickExecutor
from src.safety.controller import BotState, SafetyController, SafetyConfig

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

manager = ConnectionManager()


class CommandRequest(BaseModel):
    action: str = Field(..., examples=["click", "start", "stop", "pause", "resume"])
    x: Optional[int] = None
    y: Optional[int] = None
    meta: Dict[str, Any] = Field(default_factory=dict)


class AppState:
    """Shared runtime state for inference loop."""

    def __init__(self) -> None:
        cfg_path = ROOT / "config" / "default.yaml"
        self.cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else {}
        self.safety = SafetyController(SafetyConfig())
        click_cfg = self.cfg.get("click", {})
        self.clicker = ClickExecutor(ClickConfig(**click_cfg))
        cap_cfg = self.cfg.get("capture", {})
        self.capture = ScreenCapture(CaptureConfig(**cap_cfg))
        self.fps = 0.0
        self.last_action: Optional[Dict[str, Any]] = None
        self.last_confidence = 0.0
        self.last_detections: List[dict] = []
        self._task: Optional[asyncio.Task] = None
        self._running = False

    def start_loop(self) -> None:
        if self._running:
            return
        self.safety.start()
        self._running = True
        self._task = asyncio.create_task(self._monitor_loop())

    async def stop_loop(self) -> None:
        self._running = False
        self.safety.emergency_stop("server stop")
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _monitor_loop(self) -> None:
        interval = self.cfg.get("server", {}).get("ws_push_interval_ms", 100) / 1000.0
        thumb_w = int(os.getenv("THUMBNAIL_MAX_WIDTH", "320"))
        quality = int(os.getenv("THUMBNAIL_JPEG_QUALITY", "60"))
        fps_samples: List[float] = []

        while self._running:
            t0 = time.perf_counter()
            frame = await asyncio.to_thread(self.capture.grab)

            # Placeholder detections until model wired via infer integration
            h, w = frame.shape[:2]
            self.last_detections = []
            self.last_confidence = 0.0

            thumb = frame
            if w > thumb_w:
                scale = thumb_w / w
                thumb = cv2.resize(frame, (thumb_w, int(h * scale)))
            _, buf = cv2.imencode(".jpg", thumb, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
            thumb_b64 = base64.b64encode(buf.tobytes()).decode("ascii")

            elapsed = time.perf_counter() - t0
            fps_samples.append(1.0 / max(elapsed, 1e-6))
            if len(fps_samples) > 20:
                fps_samples.pop(0)
            self.fps = sum(fps_samples) / len(fps_samples)

            await manager.broadcast(
                {
                    "type": "status",
                    "timestamp": time.time(),
                    "fps": round(self.fps, 1),
                    "state": self.safety.state.name,
                    "last_action": self.last_action,
                    "model_confidence": self.last_confidence,
                    "thumbnail_b64": thumb_b64,
                    "detections": self.last_detections,
                }
            )
            await asyncio.sleep(max(0, interval - (time.perf_counter() - t0)))

    async def handle_command(self, cmd: CommandRequest) -> Dict[str, Any]:
        action = cmd.action.lower()
        if action == "start":
            self.safety.resume()
            self.start_loop()
            return {"ok": True, "state": self.safety.state.name}
        if action == "stop":
            await self.stop_loop()
            return {"ok": True, "state": self.safety.state.name}
        if action == "pause":
            self.safety.pause("remote pause")
            return {"ok": True, "state": self.safety.state.name}
        if action == "resume":
            self.safety.resume()
            return {"ok": True, "state": self.safety.state.name}
        if action == "click":
            if cmd.x is None or cmd.y is None:
                return {"ok": False, "error": "x and y required"}
            conf = float(cmd.meta.get("confidence", 1.0))
            ok, msg = await asyncio.to_thread(
                self.clicker.click, cmd.x, cmd.y, conf, dry_run=False
            )
            self.last_action = {
                "action": "click",
                "x": cmd.x,
                "y": cmd.y,
                "confidence": conf,
                "source": cmd.meta.get("source", "api"),
                "result": msg,
            }
            return {"ok": ok, "message": msg, "state": self.safety.state.name}
        return {"ok": False, "error": f"unknown action: {action}"}


state = AppState()


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await state.stop_loop()
    state.capture.close()


app = FastAPI(title="Screen Icon Bot API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/v1/status")
async def get_status(_: str = Depends(verify_token)) -> Dict[str, Any]:
    return {
        "state": state.safety.state.name,
        "fps": round(state.fps, 1),
        "last_action": state.last_action,
        "model_confidence": state.last_confidence,
        "detections_count": len(state.last_detections),
        "recent_log": [
            {"action": e.action, "detail": e.detail, "timestamp": e.timestamp}
            for e in state.safety.action_log[-20:]
        ],
    }


@app.post("/api/v1/command")
async def post_command(
    cmd: CommandRequest,
    _: str = Depends(verify_token),
) -> Dict[str, Any]:
    return await state.handle_command(cmd)


@app.websocket("/ws/monitor")
async def ws_monitor(websocket: WebSocket):
    token = websocket.query_params.get("token")
    if token != os.getenv("API_TOKEN", "dev-secret-token-change-me"):
        await websocket.close(code=4401)
        return
    await manager.connect(websocket)
    try:
        while True:
            # Accept optional client pings / commands over WS
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text('{"type":"pong"}')
    except WebSocketDisconnect:
        await manager.disconnect(websocket)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "server.main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        reload=False,
    )
