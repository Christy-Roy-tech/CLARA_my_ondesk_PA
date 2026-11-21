import json
import os
import pathlib
from aiohttp import web, WSMsgType
from dotenv import load_dotenv

load_dotenv()
HOST = os.getenv("WS_HOST", "0.0.0.0")
HTTP_PORT = int(os.getenv("HTTP_PORT", "8000"))
WEB_DIR = pathlib.Path(__file__).parent / "web"

state = {
    "gaze": {"x": 0.0, "y": 0.0},
    "emotion": "neutral",
    "speaking": False,
    "amplitude": 0.0,
    "subtitle": "CLARA online. Ready.",
}
clients: set[web.WebSocketResponse] = set()

async def broadcast_state():
    payload = json.dumps({"type": "state", "data": state})
    for ws in list(clients):
        try:
            await ws.send_str(payload)
        except Exception:
            clients.discard(ws)

async def ws_handler(request: web.Request) -> web.WebSocketResponse:
    ws = web.WebSocketResponse(heartbeat=20)
    await ws.prepare(request)
    clients.add(ws)
    await ws.send_str(json.dumps({"type": "state", "data": state}))
    try:
        async for msg in ws:
            if msg.type == WSMsgType.TEXT:
                data = json.loads(msg.data)
                if data.get("type") == "update":
                    state.update(data.get("data", {}))
                    await broadcast_state()
    finally:
        clients.discard(ws)
    return ws

async def index_handler(request: web.Request) -> web.FileResponse:
    return web.FileResponse(WEB_DIR / "index.html")

app = web.Application()
app.router.add_get("/", index_handler)
app.router.add_get("/ws", ws_handler)
app.router.add_static("/static/", path=WEB_DIR, name="static")

if __name__ == "__main__":
    print(f"CLARA Hub starting on http://{HOST}:{HTTP_PORT}")
    web.run_app(app, host=HOST, port=HTTP_PORT)
