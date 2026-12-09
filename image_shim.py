"""Local pass-through for the task model's OpenAI-compatible endpoint (hermes-forge).

Hermes puts the images a tool returns (our `view_image`) inside the tool-result message. Gemini behind an
OpenAI-compatible endpoint ignores image parts in tool messages, though it reads them in user messages. This shim
sits between Hermes and MODEL_BASE_URL and, in each chat-completions request, turns every tool message's image
parts into a user message placed right after that turn's tool results. Everything else, including streamed
responses, passes through unchanged. It listens on 127.0.0.1 only.
"""

import json
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HEADERS = ("authorization", "content-type", "accept", "user-agent", "x-api-key")
NOTE = "Image(s) returned by the tool call(s) above, attached here so you can see them:"


def move_tool_images(body: dict) -> dict:
  msgs = body.get("messages")
  if not isinstance(msgs, list):
    return body
  out, pending = [], []
  for m in msgs:
    if pending and not (isinstance(m, dict) and m.get("role") == "tool"):
      out.append({"role": "user", "content": [{"type": "text", "text": NOTE}, *pending]})
      pending = []
    if isinstance(m, dict) and m.get("role") == "tool" and isinstance(m.get("content"), list):
      images = [p for p in m["content"] if isinstance(p, dict) and p.get("type") == "image_url"]
      if images:
        text = "\n".join(p.get("text", "") for p in m["content"] if isinstance(p, dict) and p.get("type") == "text")
        m = {**m, "content": (text + "\n(the image is attached in the next user message)").strip()}
        pending += images
    out.append(m)
  if pending:
    out.append({"role": "user", "content": [{"type": "text", "text": NOTE}, *pending]})
  body["messages"] = out
  return body


def serve(upstream: str) -> ThreadingHTTPServer:
  """Starts the shim in a daemon thread and returns the server (its port: server.server_address[1])."""
  upstream = upstream.rstrip("/")

  class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def forward(self, method: str, data: bytes | None):
      path = self.path
      # Hermes is pointed at http://127.0.0.1:<port>/v1; the upstream base already ends in /v1
      suffix = path[3:] if path.startswith("/v1") and upstream.endswith("/v1") else path
      req = urllib.request.Request(upstream + suffix, data=data, method=method,
                                   headers={k: v for k, v in self.headers.items() if k.lower() in HEADERS})
      try:
        resp = urllib.request.urlopen(req, timeout=3600)
      except urllib.error.HTTPError as exc:
        resp = exc
      except Exception as exc:  # network failure: Hermes retries
        msg = json.dumps({"error": {"message": f"shim upstream: {exc}", "type": "upstream_error"}}).encode()
        self.send_response(502)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(msg)))
        self.end_headers()
        self.wfile.write(msg)
        return
      self.send_response(resp.status if hasattr(resp, "status") else resp.code)
      for k, v in resp.headers.items():
        if k.lower() not in ("transfer-encoding", "content-length", "connection", "content-encoding"):
          self.send_header(k, v)
      self.send_header("Transfer-Encoding", "chunked")
      self.end_headers()
      try:
        while True:
          chunk = resp.read1(65536) if hasattr(resp, "read1") else resp.read(65536)
          if not chunk:
            break
          self.wfile.write(f"{len(chunk):x}\r\n".encode() + chunk + b"\r\n")
          self.wfile.flush()
        self.wfile.write(b"0\r\n\r\n")
        self.wfile.flush()
      except (BrokenPipeError, ConnectionResetError):
        pass

    def handle(self):
      try:
        super().handle()
      except (ConnectionResetError, BrokenPipeError):
        pass  # Hermes dropped an idle keep-alive connection

    def do_POST(self):
      data = self.rfile.read(int(self.headers.get("Content-Length") or 0))
      if self.path.rstrip("/").endswith("/chat/completions"):
        try:
          data = json.dumps(move_tool_images(json.loads(data))).encode()
        except ValueError:
          pass
      self.forward("POST", data)

    def do_GET(self):
      self.forward("GET", None)

    def log_message(self, *args):
      pass

  server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
  server.daemon_threads = True
  threading.Thread(target=server.serve_forever, daemon=True).start()
  return server
