# -*- coding: utf-8 -*-
"""
企业数据资产目录与质量巡检助手 —— 在线演示服务
作者: 祁舒颖 (202364103)
说明: 仅使用 Python 标准库实现，包含账号密码登录、服务端会话、登录后访问巡检应用。
"""
import os
import hmac
import hashlib
import secrets
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
APP_HTML = os.path.join(BASE_DIR, "app.html")
LOGIN_HTML = os.path.join(BASE_DIR, "templates", "login.html")
STATIC_DIR = os.path.join(BASE_DIR, "static")

# 演示账号（账号密码登录，服务端校验）
# 密码在服务端以 SHA-256 加盐存储，前端不出现明文校验逻辑
_SALT = "qsy-202364103-dataquality"
def _pw(password: str) -> str:
    return hashlib.sha256((_SALT + password).encode("utf-8")).hexdigest()

USERS = {
    "202364103": {"password_hash": _pw("202364103"), "name": "祁舒颖", "role": "演示账号 / 作者"},
    "demo":      {"password_hash": _pw("demo1234"),   "name": "评审演示", "role": "评审演示账号"},
    "teacher":   {"password_hash": _pw("teacher123"), "name": "评审教师", "role": "评审教师账号"},
}

# 会话存储: token -> {"user":..., "expire": datetime}
SESSIONS = {}
SESSION_TTL_HOURS = 12
COOKIE_NAME = "qsy_session"
# 启动时生成签名密钥（重启后旧会话失效，属正常行为）
SIGN_KEY = secrets.token_hex(16)


def sign(token: str) -> str:
    return token + "." + hmac.new(SIGN_KEY.encode(), token.encode(), hashlib.sha256).hexdigest()[:24]


def verify(signed: str):
    if not signed or "." not in signed:
        return None
    token, sig = signed.rsplit(".", 1)
    expect = sign(token).rsplit(".", 1)[1]
    if not hmac.compare_digest(sig, expect):
        return None
    sess = SESSIONS.get(token)
    if not sess:
        return None
    if datetime.now() > sess["expire"]:
        SESSIONS.pop(token, None)
        return None
    return sess


def current_user(handler):
    cookie = handler.headers.get("Cookie", "")
    token = None
    for part in cookie.split(";"):
        if part.strip().startswith(COOKIE_NAME + "="):
            token = part.strip().split("=", 1)[1]
            break
    return verify(token)


def read_file(path):
    with open(path, "rb") as f:
        return f.read()


def render_login(error=""):
    html = read_file(LOGIN_HTML).decode("utf-8")
    display = "block" if error else "none"
    html = html.replace("{{ERROR}}", error).replace("{{ERROR_DISPLAY}}", display)
    return html.encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    server_version = "QualityInspectionDemo/1.0"

    def log_message(self, fmt, *args):
        # 精简日志，仅记录方法与路径
        print("[%s] %s - %s" % (datetime.now().strftime("%H:%M:%S"), self.command, args[0] if args else ""))

    def _send(self, status, body, content_type="text/html; charset=utf-8", extra_headers=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if extra_headers:
            for k, v in extra_headers:
                self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _redirect(self, location, set_cookie=None):
        headers = [("Location", location)]
        if set_cookie:
            headers.append(("Set-Cookie", set_cookie))
        self._send(302, b"", "text/plain; charset=utf-8", headers)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path

        if path == "/health":
            self._send(200, b"OK", "text/plain; charset=utf-8")
            return

        if path in ("/logout", "/api/logout"):
            cookie = self.headers.get("Cookie", "")
            for part in cookie.split(";"):
                if part.strip().startswith(COOKIE_NAME + "="):
                    signed = part.strip().split("=", 1)[1]
                    token = signed.rsplit(".", 1)[0] if "." in signed else signed
                    SESSIONS.pop(token, None)
            self._redirect("/?logged_out=1", set_cookie=f"{COOKIE_NAME}=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")
            return

        if path in ("/", "/index.html", ""):
            user = current_user(self)
            if not user:
                err = "您已安全退出登录。" if "logged_out=1" in self.path else ""
                self._send(200, render_login(err))
                return
            self._send(200, read_file(APP_HTML))
            return

        if path == "/app":
            if not current_user(self):
                self._redirect("/")
                return
            self._send(200, read_file(APP_HTML))
            return

        if path == "/api/me":
            user = current_user(self)
            if not user:
                self._send(401, b'{"error":"not logged in"}', "application/json; charset=utf-8")
                return
            import json
            body = json.dumps({"name": user["user"]["name"], "role": user["user"]["role"]}, ensure_ascii=False).encode("utf-8")
            self._send(200, body, "application/json; charset=utf-8")
            return

        if path.startswith("/static/"):
            if not current_user(self):
                self._redirect("/")
                return
            rel = urllib.parse.unquote(path[len("/static/"):])
            target = os.path.normpath(os.path.join(STATIC_DIR, rel))
            if not target.startswith(STATIC_DIR):
                self._send(403, b"Forbidden", "text/plain; charset=utf-8")
                return
            if not os.path.exists(target):
                self._send(404, b"Not Found", "text/plain; charset=utf-8")
                return
            ctype = "image/png" if target.lower().endswith(".png") else "application/octet-stream"
            self._send(200, read_file(target), ctype)
            return

        self._send(404, b"404 Not Found", "text/plain; charset=utf-8")

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        if path in ("/login", "/api/login"):
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8", "replace")
            data = urllib.parse.parse_qs(raw, keep_blank_values=True)
            username = data.get("username", [""])[0].strip()
            password = data.get("password", [""])[0]
            user = USERS.get(username)
            if user and hmac.compare_digest(user["password_hash"], _pw(password)):
                token = secrets.token_urlsafe(24)
                SESSIONS[token] = {"user": user, "expire": datetime.now() + timedelta(hours=SESSION_TTL_HOURS)}
                cookie = f"{COOKIE_NAME}={sign(token)}; Path=/; HttpOnly; SameSite=Lax"
                self._redirect("/", set_cookie=cookie)
            else:
                self._send(200, render_login("账号或密码错误，请重试。"))
            return

        self._send(404, b"404 Not Found", "text/plain; charset=utf-8")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"Starting QualityInspectionDemo on 0.0.0.0:{port}")
    httpd = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    httpd.serve_forever()
