import json
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import db

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

ALLOWED_PROGRESS = {"初学", "进阶", "熟练"}
ALLOWED_SPREAD = {"单张", "三张", "凯尔特十字", "七星阵", "自定义"}


class TarotHandler(BaseHTTPRequestHandler):
    def _send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        return {}

    def _serve_static(self, path):
        if path == "/" or path == "":
            path = "/index.html"
        filepath = os.path.join(STATIC_DIR, path.lstrip("/"))
        if not os.path.isfile(filepath):
            self.send_error(404)
            return
        ext = os.path.splitext(filepath)[1]
        content_types = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".png": "image/png",
            ".ico": "image/x-icon",
        }
        ct = content_types.get(ext, "application/octet-stream")
        with open(filepath, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ct)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        params = parse_qs(parsed.query)

        if path.startswith("/api"):
            self._handle_api_get(path, params)
        else:
            self._serve_static(parsed.path)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")

        if path.startswith("/api"):
            self._handle_api_post(path)
        else:
            self.send_error(404)

    def _handle_api_get(self, path, params):
        if path == "/api/members":
            self._send_json(db.get_all_members())
        elif path == "/api/readings/public":
            self._send_json(db.get_public_readings())
        elif path == "/api/readings/member":
            mid = params.get("member_id", [None])[0]
            if not mid:
                self._send_json({"error": "member_id required"}, 400)
            else:
                self._send_json(db.get_member_readings(int(mid)))
        elif path == "/api/stats/member":
            mid = params.get("member_id", [None])[0]
            if not mid:
                self._send_json({"error": "member_id required"}, 400)
            else:
                self._send_json(db.get_member_stats(int(mid)))
        elif path == "/api/stats/top5":
            self._send_json(db.get_top5_active())
        else:
            self._send_json({"error": "not found"}, 404)

    def _handle_api_post(self, path):
        data = self._read_body()
        if path == "/api/members":
            nickname = data.get("nickname", "").strip()
            progress = data.get("progress", "")
            if not nickname:
                self._send_json({"error": "昵称不能为空"}, 400)
                return
            if progress not in ALLOWED_PROGRESS:
                self._send_json({"error": "学习进度必须是初学/进阶/熟练"}, 400)
                return
            ok = db.add_member(nickname, progress)
            if ok:
                self._send_json({"success": True})
            else:
                self._send_json({"error": "昵称已存在"}, 400)
        elif path == "/api/readings":
            member_id = data.get("member_id")
            reading_date = data.get("reading_date", "").strip()
            spread_type = data.get("spread_type", "")
            question = data.get("question", "").strip()
            interpretation = data.get("interpretation", "").strip()
            is_public = data.get("is_public", False)
            if not member_id:
                self._send_json({"error": "请选择成员"}, 400)
                return
            if not reading_date:
                self._send_json({"error": "请选择日期"}, 400)
                return
            if spread_type not in ALLOWED_SPREAD:
                self._send_json({"error": "牌阵类型不合法"}, 400)
                return
            if not question:
                self._send_json({"error": "问题描述不能为空"}, 400)
                return
            if not interpretation:
                self._send_json({"error": "解读内容不能为空"}, 400)
                return
            db.add_reading(member_id, reading_date, spread_type, question, interpretation, is_public)
            self._send_json({"success": True})
        elif path == "/api/readings/like":
            db.like_reading(data.get("reading_id"))
            self._send_json({"success": True})
        else:
            self._send_json({"error": "not found"}, 404)

    def log_message(self, format, *args):
        pass


def main():
    db.init_db()
    server = HTTPServer(("127.0.0.1", 5739), TarotHandler)
    print("塔罗牌学习社群工具已启动 → http://localhost:5739")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
        print("\n服务已停止")


if __name__ == "__main__":
    main()
