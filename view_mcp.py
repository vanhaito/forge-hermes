"""Stdio MCP server giving Hermes a `view_image` tool for the task container (hermes-forge).

Renders an image file or one PDF page inside the task container (through the kit's local relay, TASK_RELAY_URL),
optionally crops a region, downsizes it, and returns it as an MCP image block, which Hermes attaches natively to
the model. Nothing leaves the machine except through the model endpoint, as with any other tool result.
"""

import base64
import json
import os
import posixpath
import shlex
import sys
import urllib.request

RELAY = os.environ["TASK_RELAY_URL"]
WORKDIR = os.environ.get("TASK_WORKDIR", "/")
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
MAX_IMAGE = 4 << 20
GRADING = ("tests", "verifiers", "verifier", "helpers", "solution", "solutions", ".golden_snapshots")

RENDER = r"""
import os, subprocess, sys
src, page, dpi, region, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]
MAX_SIDE = 1800
os.makedirs(os.path.dirname(out), exist_ok=True)
png = out + ".png"
if src.lower().endswith(".pdf"):
    done = False
    try:
        import fitz
        doc = fitz.open(src)
        print("pages:", doc.page_count, file=sys.stderr)
        doc[page - 1].get_pixmap(dpi=dpi).save(png)
        done = True
    except Exception as exc:
        print("pymupdf:", exc, file=sys.stderr)
    if not done:
        subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-r", str(dpi), "-png", "-singlefile",
                        src, out], check=True)
    src = png
try:
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(src)
    try:
        im.seek(0)
    except Exception:
        pass
    im = im.convert("RGB")
    if region:
        x0, y0, x1, y1 = [min(max(float(v), 0.0), 1.0) for v in region.split(",")]
        w, h = im.size
        if x1 > x0 and y1 > y0:
            im = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    print("size:", im.size, file=sys.stderr)
    im.thumbnail((MAX_SIDE, MAX_SIDE))
    im.save(out + ".jpg", quality=85)
    print(out + ".jpg")
except ImportError:
    print(src)
"""

TOOL = {
    "name": "view_image",
    "description": (
        "Look at an image (png, jpg, gif, webp, bmp, tif) or one page of a PDF in the task container: drawings,"
        " plans, sections, schedules, scanned pages, plots. Use region to zoom into part of it (title blocks,"
        " dimensions, callouts, small notes); raise dpi for small text in PDFs."),
    "inputSchema": {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Image or PDF path (absolute or relative to the workdir)."},
            "page": {"type": "integer", "description": "PDF page, 1-based (default 1)."},
            "dpi": {"type": "integer", "description": "PDF render resolution (default 110, up to 300)."},
            "region": {"type": "string", "description": "Crop 'x0,y0,x1,y1' as fractions from the top left,"
                       " e.g. '0.5,0.5,1,1' for the bottom-right quarter."},
        },
        "required": ["path"],
    },
}


def relay(route, **fields):
  req = urllib.request.Request(f"{RELAY}/{route}", data=json.dumps(fields).encode(), method="POST",
                               headers={"Content-Type": "application/json"})
  with OPENER.open(req, timeout=900) as resp:
    return json.loads(resp.read())


def view(args):
  path = args.get("path") or ""
  src = posixpath.normpath(path if path.startswith("/") else posixpath.join(WORKDIR, path))
  if any(part in GRADING for part in src.split("/")):
    return [{"type": "text", "text": "refused: that path is in a folder that may hold grading material"}], True
  page = max(1, int(args.get("page") or 1))
  dpi = min(300, max(36, int(args.get("dpi") or 110)))
  region = "".join(c for c in str(args.get("region") or "") if c in "0123456789.,")
  out = f"/tmp/work/view/v{os.getpid()}_{abs(hash((src, page, dpi, region))) % 10**8}"
  cmd = ("python3 - " + " ".join(shlex.quote(str(x)) for x in (src, page, dpi, region, out))
         + " <<'PLE_RENDER'\n" + RENDER + "\nPLE_RENDER")
  r = relay("exec", command=cmd, timeout_sec=120)
  lines = (r.get("output") or "").strip().splitlines()
  shown = lines[-1].strip() if lines else ""
  if r.get("exit_code") != 0 or not shown.startswith("/"):
    if src.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp")):
      shown = src
    else:
      return [{"type": "text", "text": f"could not render {path}: {(r.get('output') or '')[-1200:]}"}], True
  f = relay("read_file", path=shown)
  if not f.get("ok"):
    return [{"type": "text", "text": f"could not read the rendered image: {f.get('error')}"}], True
  data = base64.b64decode(f["content_b64"])
  if len(data) > MAX_IMAGE:
    return [{"type": "text", "text": f"the rendered image is {len(data)} bytes; use a lower dpi or a region"}], True
  mime = "image/jpeg" if data[:3] == b"\xff\xd8\xff" else "image/png" if data[:4] == b"\x89PNG" else (
      "image/gif" if data[:4] == b"GIF8" else "image/webp")
  info = " ".join(l for l in lines[:-1] if l.startswith(("pages:", "size:")))
  label = f"{path}" + (f" page {page}" if src.lower().endswith(".pdf") else "") + (f" region {region}" if region else "")
  return [{"type": "image", "data": base64.b64encode(data).decode(), "mimeType": mime},
          {"type": "text", "text": f"{label} {info}".strip()}], False


def send(msg):
  sys.stdout.write(json.dumps(msg) + "\n")
  sys.stdout.flush()


def main():
  for raw in sys.stdin:
    try:
      req = json.loads(raw)
    except ValueError:
      continue
    rid, method = req.get("id"), req.get("method")
    if rid is None:
      continue  # notifications
    if method == "initialize":
      ver = (req.get("params") or {}).get("protocolVersion") or "2025-06-18"
      send({"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": ver, "capabilities": {"tools": {}},
                                                     "serverInfo": {"name": "taskview", "version": "1"}}})
    elif method == "tools/list":
      send({"jsonrpc": "2.0", "id": rid, "result": {"tools": [TOOL]}})
    elif method == "tools/call":
      params = req.get("params") or {}
      try:
        content, is_error = view(params.get("arguments") or {}) if params.get("name") == "view_image" else (
            [{"type": "text", "text": "unknown tool"}], True)
      except Exception as exc:  # report, never crash the server
        content, is_error = [{"type": "text", "text": f"error: {type(exc).__name__}: {exc}"}], True
      send({"jsonrpc": "2.0", "id": rid, "result": {"content": content, "isError": is_error}})
    elif method == "ping":
      send({"jsonrpc": "2.0", "id": rid, "result": {}})
    else:
      send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"unknown method {method}"}})


if __name__ == "__main__":
  main()
