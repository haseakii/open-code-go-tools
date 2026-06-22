"""
Headroom 压缩微服务
ocgt 代理在转发请求前调用此服务压缩 messages，减少 token 消耗。

启动:
    python compress_server.py

默认监听 127.0.0.1:8790
"""

import json
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler


class CompressHandler(BaseHTTPRequestHandler):
    """接收 POST / 请求，body 为 {"messages": [...]}，返回压缩后的 messages。"""

    def do_POST(self):
        raw_len = self.headers.get("Content-Length")
        if raw_len is None:
            self._error(411, "Content-Length header required")
            return
        try:
            length = int(raw_len)
        except ValueError:
            self._error(400, "invalid Content-Length")
            return
        body = self.rfile.read(length)

        try:
            data = json.loads(body)
        except json.JSONDecodeError as e:
            self._error(400, f"invalid JSON: {e}")
            return

        messages = data.get("messages", [])
        compressed = self._compress(messages)

        resp = json.dumps({"compressed": compressed}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(resp)))
        self.end_headers()
        self.wfile.write(resp)

    def do_GET(self):
        """健康检查"""
        resp = json.dumps({"status": "ok", "service": "headroom-compress"}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(resp)))
        self.end_headers()
        self.wfile.write(resp)

    def _compress(self, messages):
        from headroom import compress
        return compress(messages)

    def _error(self, code, msg):
        resp = json.dumps({"error": str(msg)}).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(resp)))
        self.end_headers()
        self.wfile.write(resp)

    def log_message(self, format, *args):
        if args and len(args) > 1 and "200" not in str(args[1]):
            logging.info("Compress %s %s", args[0], args[1])


if __name__ == "__main__":
    host = "127.0.0.1"
    port = 8790
    server = HTTPServer((host, port), CompressHandler)
    print(f"[Headroom] Compress server running on http://{host}:{port}")
    print(f"[Headroom] Configure ocgt: compress=true, compress_endpoint=http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[Headroom] Shutting down...")
        server.server_close()
