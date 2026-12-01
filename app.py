"""Napkin to Stack in the browser. Runs on this computer only.

    python app.py        then open http://localhost:8790
"""
import base64
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import napkin

PORT = 8790
ROOT = Path(__file__).parent
SAMPLES = {p.name: p for p in (ROOT / "samples").glob("*.png")}
TOKEN = secrets.token_urlsafe(24)  # the page sends it back, so other websites cannot drive this server
MAX_UPLOAD = 20 * 1024 * 1024

lock = threading.Lock()
events: list[dict] = []
state = {"agent": None, "stack": None, "busy": False, "tools_seen": set()}


def add(kind: str, **data) -> None:
    with lock:
        events.append({"id": len(events) + 1, "kind": kind, **data})


napkin.LISTENERS.append(lambda kind, data: add(kind, **data))


def on_stream(**kw) -> None:
    """Strands calls this as the model streams text and starts tools."""
    if kw.get("data"):
        add("text", text=kw["data"])
    tool_use = kw.get("current_tool_use") or {}
    if tool_use.get("toolUseId") and tool_use["toolUseId"] not in state["tools_seen"]:
        state["tools_seen"].add(tool_use["toolUseId"])
        add("tool", name=tool_use.get("name", ""))


def run(prompt) -> None:
    try:
        state["agent"](prompt)
    except Exception as e:  # show the failure in the page instead of dying silently
        add("error", message=f"{type(e).__name__}: {e}")
    finally:
        state["busy"] = False
        add("status", busy=False, pending=state["stack"] in napkin.PENDING)


def start(prompt) -> bool:
    with lock:
        if state["busy"]:
            return False
        state["busy"] = True
    add("status", busy=True, pending=False)
    threading.Thread(target=run, args=(prompt,), daemon=True).start()
    return True


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, code: int, body, ctype: str = "application/json") -> None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            html = (ROOT / "web" / "index.html").read_text().replace("__TOKEN__", TOKEN)
            return self.send(200, html.encode(), "text/html; charset=utf-8")
        if url.path.startswith("/samples/") and url.path[9:] in SAMPLES:
            return self.send(200, SAMPLES[url.path[9:]].read_bytes(), "image/png")
        if url.path == "/api/events":
            since = int(parse_qs(url.query).get("since", ["0"])[0] or 0)
            with lock:
                return self.send(200, {"events": events[since:], "busy": state["busy"]})
        self.send(404, {"error": "Not found"})

    def do_POST(self):
        if not secrets.compare_digest(self.headers.get("X-Token", ""), TOKEN):
            return self.send(403, {"error": "Reload the page and try again."})
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length > MAX_UPLOAD:
            return self.send(413, {"error": "That picture is too big (20 MB at most)."})
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return self.send(400, {"error": "Bad request."})
        if state["busy"]:
            return self.send(409, {"error": "The agent is still working. Wait for it to finish."})

        if self.path == "/api/start":
            try:
                raw = (SAMPLES[body["sample"]].read_bytes() if body.get("sample") in SAMPLES
                       else base64.b64decode(body.get("image", "")))
                fmt, image = napkin.prepare_image(raw)
            except Exception:
                return self.send(400, {"error": "That file is not a picture I can read. Use a JPG or PNG."})
            name = napkin.safe_name(str(body.get("name") or "demo"))
            state.update(agent=napkin.build_agent(callback_handler=on_stream), stack=name)
            napkin.ATTEMPTS["n"] = 0
            napkin.PENDING.pop(name, None)
            add("reset", stack=name, region=napkin.REGION)
            start([
                {"image": {"format": fmt, "source": {"bytes": image}}},
                {"text": f"Here is my architecture sketch. Build it as the stack named {name}."},
            ])
            return self.send(200, {"stack": name})

        if state["agent"] is None:
            return self.send(400, {"error": "Start with a sketch first."})
        name = state["stack"]

        if self.path == "/api/chat":
            text = str(body.get("text", "")).strip()[:2000]
            if not text:
                return self.send(400, {"error": "Type a message first."})
            napkin.ATTEMPTS["n"] = 0
            add("user", text=text)
            start(text)
            return self.send(200, {})

        if self.path == "/api/deploy":
            change_set = napkin.PENDING.get(name)
            if not change_set:
                return self.send(400, {"error": "There is nothing waiting to deploy."})
            if body.get("approve") is True:
                napkin.APPROVED.add(change_set)  # the only way a deploy gets approved: this click
                add("user", text="Deploy it.")
                start(f"Yes, deploy {name} now, then show me the stack outputs.")
            else:
                napkin.PENDING.pop(name, None)
                add("user", text="Not now.")
                add("note", text="Not deployed. The template is saved. Ask for a change below.")
            return self.send(200, {})

        self.send(404, {"error": "Not found"})


if __name__ == "__main__":
    print(f"Napkin to Stack is running at http://localhost:{PORT}  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
