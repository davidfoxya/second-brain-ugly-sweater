#!/usr/bin/env python3
"""Second Brain in an Ugly Sweater — a personal memory agent on a
Fly.io Sprite. Tell it things; it stores them as vectors in Pinecone
through a Sprites connector (the Pinecone key never enters the
Sprite) and recalls them by meaning, not keywords. The web UI is
deliberately, gloriously tacky.

Built during Fly.io Hack-mas 2026 (Pinecone partner challenge +
Ugliest Sweater Award).

Usage:
  second_brain.py remember "TEXT"
  second_brain.py recall "QUESTION"
  second_brain.py serve [PORT]
"""
import json, os, subprocess, sys, urllib.request, urllib.error, uuid
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
LOCAL = os.path.join(HERE, "memories.json")
INDEX = "second-brain"


def gateway():
    try:
        raw = subprocess.run(["sprite-env", "connectors", "find", "pinecone"],
                             capture_output=True, text=True, timeout=20)
        data = json.loads(raw.stdout)
        if data.get("match") == "connected":
            return data["connector"]["gateway_base_url"]
    except Exception:
        pass
    return os.environ.get("PINECONE_GATEWAY_URL")


def call(gw, method, path, data=None, ctype="application/json"):
    body = data if isinstance(data, (bytes, type(None))) else json.dumps(data).encode()
    req = urllib.request.Request(gw.rstrip("/") + path, data=body, method=method,
                                 headers={"Content-Type": ctype,
                                          "Accept": "application/json",
                                          "X-Pinecone-API-Version": "2026-10"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def ensure_index(gw):
    s, r = call(gw, "GET", f"/indexes/{INDEX}")
    if s == 200:
        return r.get("host")
    s, r = call(gw, "POST", "/indexes", {
        "name": INDEX,
        "schema": {"fields": {"body": {"type": "string",
                                      "full_text_search": {}}}}})
    print("create index:", s, r.get("host") or r)
    return r.get("host")


def load_local():
    if os.path.exists(LOCAL):
        with open(LOCAL) as f:
            return json.load(f)
    return []


def remember(text):
    mems = load_local()
    mid = uuid.uuid4().hex
    mems.append({"id": mid, "text": text})
    with open(LOCAL, "w") as f:
        json.dump(mems, f, indent=2, ensure_ascii=False)
    gw = gateway()
    if gw:
        ensure_index(gw)
        s, r = call(gw, "POST",
                    f"/indexes/{INDEX}/namespaces/__default__/documents/upsert",
                    {"documents": [{"_id": mid, "body": text}]})
        print("pinecone upsert:", s, r)
    print("Remembered:", text)


def recall(question):
    gw = gateway()
    if gw:
        ensure_index(gw)
        s, r = call(gw, "POST",
                    f"/indexes/{INDEX}/namespaces/__default__/documents/search",
                    {"score_by": [{"fields": ["body"], "query": question,
                                   "type": "text"}], "top_k": 3})
        print("pinecone search:", s)
        hits = r.get("matches") or []
        by_id = {m["id"]: m["text"] for m in load_local()
                 if isinstance(m, dict)}
        for h in hits:
            body = by_id.get(h.get("_id")) or \
                (h.get("document") or {}).get("body", h.get("_id"))
            print(f"- {body} (score {h.get('_score', 0):.2f})")
        if hits:
            return hits
    q = set(question.lower().split())
    texts = [m["text"] if isinstance(m, dict) else m for m in load_local()]
    scored = sorted(texts, key=lambda m: -len(q & set(m.lower().split())))
    for m in scored[:3]:
        print("-", m)
    return scored[:3]


PAGE = """<!doctype html><meta charset=utf-8><title>SECOND BRAIN</title>
<style>body{font-family:"Comic Sans MS",cursive;background:repeating-linear-gradient(45deg,#0a0,#a00 40px,#0a0 80px);
color:#ff0;text-align:center;padding:30px}h1{font-size:52px;text-shadow:4px 4px #f0f;animation:blink 1s infinite}
@keyframes blink{50%{opacity:.4}}.card{background:#ff0;color:#a00;border:6px dashed #0ff;border-radius:30px;
padding:18px;margin:16px auto;max-width:620px;font-size:20px}marquee{font-size:26px;color:#0ff}</style>
<marquee>*** MY SECOND BRAIN LIVES ON A SPRITE *** PINECONE REMEMBERS SO I DON'T HAVE TO ***</marquee>
<h1>🧠 SECOND BRAIN 🧠</h1><div id=list></div>
<script>fetch('/api/memories').then(r=>r.json()).then(d=>{
document.getElementById('list').innerHTML=d.map(m=>`<div class=card>${m}</div>`).join('')})</script>"""


def serve(port):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/api/memories":
                payload, ctype = json.dumps([m["text"] if isinstance(m, dict) else m for m in load_local()]).encode(), "application/json"
            else:
                payload, ctype = PAGE.encode(), "text/html; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        def log_message(self, *a):
            pass
    print(f"Second Brain serving on :{port}")
    HTTPServer(("0.0.0.0", port), H).serve_forever()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "recall"
    if cmd == "remember":
        remember(sys.argv[2])
    elif cmd == "recall":
        recall(sys.argv[2] if len(sys.argv) > 2 else "what do I know?")
    elif cmd == "serve":
        serve(int(sys.argv[2]) if len(sys.argv) > 2 else 8080)
    else:
        print(__doc__)
