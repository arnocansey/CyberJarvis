"""FastAPI server: WebSocket protocol + REST endpoints (see docs/TOOL_SPEC.md)."""
from __future__ import annotations

import asyncio
import os
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from starlette.background import BackgroundTask

from . import audit, hub, memory, monitor, timeline, voice, wakeword
from . import mcp_client
from .agent.factory import make_session
from .brain.provider import get_provider, provider_status
from .config import settings
from .runtime_settings import apply_patch, snapshot as settings_snapshot
from .tools import system

_monitor_task: asyncio.Task | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _monitor_task
    _monitor_task = asyncio.create_task(monitor.monitor_loop())
    yield
    if _monitor_task:
        _monitor_task.cancel()
        try:
            await _monitor_task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="CyberJarvis", version="0.2.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root() -> dict:
    prov = get_provider()
    return {
        "name": "CyberJarvis",
        "version": "0.2.0",
        "provider": prov.name,
        "demo_mode": settings.demo_mode,
        "virustotal_enabled": settings.virustotal_enabled,
        "agent_mode": settings.agent_mode,
    }


@app.get("/api/health")
def health(refresh: bool = False) -> dict:
    return {
        "provider": provider_status(refresh=refresh),
        "demo_mode": settings.demo_mode,
        "virustotal_enabled": settings.virustotal_enabled,
        "settings": settings_snapshot(),
        "voice": voice.status(),
        "wakeword": wakeword.status(),
    }


@app.get("/api/settings")
def get_settings() -> dict:
    return settings_snapshot()


@app.patch("/api/settings")
def patch_settings(body: dict) -> dict:
    return apply_patch(body or {})


@app.get("/api/audit")
def get_audit(limit: int = 50) -> dict:
    return {"entries": audit.recent(limit)}


@app.get("/api/memory")
def get_memory(session_id: str | None = None, limit: int = 100) -> dict:
    return {"messages": memory.recent_messages(session_id, limit)}


@app.get("/api/export/report.md")
def export_report_md(session_id: str | None = None) -> PlainTextResponse:
    return PlainTextResponse(memory.export_markdown(session_id), media_type="text/markdown")


@app.get("/api/export/report.json")
def export_report_json(session_id: str | None = None) -> dict:
    return memory.export_json(session_id)


@app.get("/api/timeline")
def get_timeline(limit: int = 80) -> dict:
    return {"events": timeline.recent(limit)}


@app.get("/api/playbooks")
def get_playbooks() -> dict:
    from .tools import playbooks as pb
    return pb.list_playbooks()


@app.get("/api/mcp/servers")
def get_mcp_servers() -> dict:
    return mcp_client.list_mcp_servers()


@app.get("/api/reminders")
def get_reminders(include_done: bool = False, limit: int = 30) -> dict:
    from .tools import reminders as rem
    return rem.list_reminders(include_done, limit)


@app.get("/api/plugins")
def get_plugins() -> dict:
    from .tools import plugins as plug
    return plug.list_plugins()


@app.get("/api/status")
def get_status() -> dict:
    info = system.system_info()
    return {"cpu": info["cpu_percent"], "mem": info["mem_percent"], "host": info["hostname"]}


@app.get("/api/voice/health")
def voice_health() -> dict:
    return voice.status()


@app.get("/api/wakeword/health")
def wakeword_health() -> dict:
    return wakeword.status()


@app.post("/api/wakeword/detect")
async def wakeword_detect(request: Request) -> JSONResponse:
    pcm = await request.body()
    rate = int(request.headers.get("x-sample-rate", "16000"))
    result = await asyncio.to_thread(wakeword.detect_pcm16, pcm, rate)
    code = 200 if result.get("ok", True) else 503
    return JSONResponse(result, status_code=code)


@app.post("/api/stt")
async def stt(request: Request) -> JSONResponse:
    audio = await request.body()
    ctype = request.headers.get("content-type", "")
    suffix = ".wav" if "wav" in ctype else (".ogg" if "ogg" in ctype else ".webm")
    result = await asyncio.to_thread(voice.transcribe, audio, suffix)
    code = 200 if result.get("ok") else 503
    return JSONResponse(result, status_code=code)


@app.post("/api/tts", response_model=None)
async def tts(payload: dict) -> JSONResponse | FileResponse:
    text = (payload or {}).get("text", "")
    result = await asyncio.to_thread(voice.synthesize, text)
    if not result.get("ok"):
        return JSONResponse(result, status_code=503)
    path = result["path"]
    cleanup = BackgroundTask(lambda: os.path.exists(path) and os.unlink(path))
    return FileResponse(path, media_type="audio/wav", background=cleanup)


class Connection:
    """Per-WebSocket state: routes confirm responses to awaiting futures."""

    def __init__(self, ws: WebSocket) -> None:
        self.ws = ws
        self.session = make_session()
        self.pending: dict[str, asyncio.Future] = {}

    async def emit(self, event: dict) -> None:
        await self.ws.send_json(event)

    async def confirm(self, action: str, args: dict, reason: str) -> bool:
        confirm_id = f"c_{uuid.uuid4().hex[:8]}"
        loop = asyncio.get_running_loop()
        fut: asyncio.Future = loop.create_future()
        self.pending[confirm_id] = fut
        await self.emit({
            "type": "confirm_request", "id": confirm_id,
            "action": action, "args": args, "reason": reason,
        })
        try:
            return await asyncio.wait_for(fut, timeout=120)
        except asyncio.TimeoutError:
            return False
        finally:
            self.pending.pop(confirm_id, None)

    def resolve_confirm(self, confirm_id: str, approved: bool) -> None:
        fut = self.pending.get(confirm_id)
        if fut and not fut.done():
            fut.set_result(approved)


async def _status_pusher(conn: Connection) -> None:
    try:
        while True:
            try:
                await conn.emit({
                    "type": "status_update",
                    "cpu": system.system_info()["cpu_percent"],
                    "mem": system.system_info()["mem_percent"],
                })
            except Exception:
                break
            await asyncio.sleep(2.5)
    except asyncio.CancelledError:
        pass


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    conn = Connection(ws)
    await hub.register(conn)
    await conn.emit({"type": "assistant_final", "id": "boot", "text": "Cyber Jarvis online.", "speak": False})
    pusher = asyncio.create_task(_status_pusher(conn))
    turns: set[asyncio.Task] = set()

    try:
        while True:
            msg = await ws.receive_json()
            mtype = msg.get("type")

            if mtype == "user_message":
                turn_id = msg.get("id") or f"u_{uuid.uuid4().hex[:8]}"
                text = msg.get("text", "")

                async def _run(text=text, turn_id=turn_id) -> None:
                    try:
                        await conn.session.run_turn(text, conn.emit, conn.confirm, turn_id)
                    except Exception as exc:
                        await conn.emit({"type": "error", "id": turn_id, "code": "INTERNAL", "message": str(exc)[:200]})

                task = asyncio.create_task(_run())
                turns.add(task)
                task.add_done_callback(turns.discard)

            elif mtype == "confirm_response":
                conn.resolve_confirm(msg.get("id", ""), bool(msg.get("approved")))

            elif mtype == "cancel_turn":
                for t in list(turns):
                    t.cancel()
                await conn.emit({"type": "turn_cancelled", "id": msg.get("id", "")})

            elif mtype == "ping":
                await conn.emit({"type": "pong"})

    except WebSocketDisconnect:
        pass
    finally:
        await hub.unregister(conn)
        pusher.cancel()
        for t in turns:
            t.cancel()


def main() -> None:
    import uvicorn

    uvicorn.run(app, host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
