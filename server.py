import json
import os
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler

class PutHandler(SimpleHTTPRequestHandler):
    def do_PUT(self):
        """支持 PUT 方法，用于 index.html 写回 save_c.json"""
        path = self.translate_path(self.path)
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(body)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(b'{"status":"ok"}')

    def do_OPTIONS(self):
        """处理预检请求"""
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, PUT, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


if __name__ == "__main__":
    # 切换到脚本所在目录
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    port = 8000
    server = HTTPServer(("0.0.0.0", port), PutHandler)
    print(f"[server] 服务器运行在 http://localhost:{port}")
    print("[server] 支持 PUT 方法，按 Ctrl+C 停止")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[server] 服务器已停止")
        server.server_close()
