"""MCP tool: argus_session — 管理 Argus/JANUS 本地 Chrome SSO 会话。

改写自 my-skills/xh-smart/xh-sso-access/tools/argus_session.py(152 行,只读参照)。
原 CLI 工具的 3 个子命令(ensure-window/verify-cookie/extract-cookie)聚合为单个 MCP 工具,
通过 action 参数路由。仅 macOS 可用(AppleScript 驱动 Google Chrome)。
"""

from __future__ import annotations

import http.server
import subprocess
import threading
import time
import urllib.parse
from typing import Any


ARGUS_FAVICON = "https://argus.xhdev.xyz/favicon.ico"


def apple_string(value: str) -> str:
    """转义字符串用于 AppleScript 字面量。"""
    return value.replace("\\", "\\\\").replace('"', '\\"')


def run_osascript(script: str, timeout: int = 30) -> str:
    """执行 AppleScript,返回 stdout。失败抛 RuntimeError。"""
    result = subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return result.stdout.strip()


def ensure_window(url: str = ARGUS_FAVICON) -> str:
    """查找或创建含 Argus/CLS tab 的 Chrome 窗口,返回 window_id。"""
    script = f'''
tell application "Google Chrome"
    set targetUrl to "{apple_string(url)}"
    set targetWindow to missing value
    repeat with w in windows
        repeat with t in tabs of w
            set u to URL of t
            if u contains "argus.xhdev.xyz" or u contains "datasight-1300455117.internal.clsconsole.tencent-cloud.com" then
                set targetWindow to w
                exit repeat
            end if
        end repeat
        if targetWindow is not missing value then exit repeat
    end repeat
    if targetWindow is missing value then set targetWindow to make new window
    set URL of active tab of targetWindow to targetUrl
    return id of targetWindow
end tell
'''
    return run_osascript(script, timeout=15)


def execute_js(window_id: str, js: str, timeout: int = 30) -> str:
    """在指定 Chrome 窗口的 active tab 执行 JavaScript,返回结果字符串。"""
    script = f'''
tell application "Google Chrome"
    return execute active tab of (first window whose id is {window_id}) javascript "{apple_string(js)}"
end tell
'''
    return run_osascript(script, timeout=timeout)


def verify_cookie(window_id: str) -> bool:
    """检查 Chrome 中是否含 argus-token cookie。"""
    execute_js(window_id, "window.location.href='https://argus.xhdev.xyz/favicon.ico'", timeout=10)
    time.sleep(1)
    return execute_js(window_id, "document.cookie.includes('argus-token') ? 'true' : 'false'") == "true"


def extract_cookie(window_id: str, port: int) -> str:
    """通过本地 HTTP 服务器 + XHR 从 Chrome 提取 document.cookie,绕开 AppleScript 截断问题。"""
    data = {"value": ""}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            data["value"] = urllib.parse.unquote(body.decode("utf-8"))
            self.send_response(200)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, *_args):
            return

    server = http.server.HTTPServer(("127.0.0.1", port), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        execute_js(window_id, f"window.location.href='{ARGUS_FAVICON}'", timeout=10)
        time.sleep(1)
        execute_js(
            window_id,
            f"var x=new XMLHttpRequest();x.open('POST','http://127.0.0.1:{port}/',false);x.send(encodeURIComponent(document.cookie))",
            timeout=15,
        )
        time.sleep(0.5)
    finally:
        server.shutdown()

    if not data["value"]:
        raise RuntimeError("No cookie data received from local Chrome")
    return data["value"]


def parse_cookies(raw: str) -> dict[str, str]:
    """解析 cookie 原始字符串为 dict。"""
    cookies: dict[str, str] = {}
    for part in raw.split(";"):
        part = part.strip()
        if "=" in part:
            key, value = part.split("=", 1)
            cookies[key] = value
    return cookies


def register(mcp, log_fn) -> None:
    """注册 argus_session 工具到 FastMCP。"""

    @mcp.tool()
    def argus_session(
        action: str = "ensure-window",
        window_id: str = "",
        url: str = "",
        port: int = 9877,
    ) -> dict[str, Any]:
        """管理 Argus/JANUS 本地 Chrome SSO 会话(仅 macOS)。

        Args:
            action: 操作类型
                - "ensure-window": 查找/创建含 Argus tab 的 Chrome 窗口,返回 window_id
                - "verify-cookie": 检查 argus-token cookie 是否存在
                - "extract-cookie": 提取 document.cookie 并解析(含 argus-token)
            window_id: Chrome 窗口 ID(verify-cookie/extract-cookie 需要;
                       留空时自动调用 ensure-window 获取新窗口)
            url: ensure-window 导航 URL(留空用默认 ARGUS_FAVICON)
            port: extract-cookie 本地 HTTP 服务器端口(默认 9877)

        Returns:
            JSON,字段依 action 而异:
            - ensure-window: {window_id, url}
            - verify-cookie: {window_id, has_argus_token}
            - extract-cookie: {window_id, cookie_names, has_argus_token, argus_token, raw_cookie}
            失败时返回 {error, message}
        """
        log_fn(f"argus_session called: action={action} window_id={window_id} port={port}")

        try:
            if action == "ensure-window":
                target_url = url or ARGUS_FAVICON
                wid = ensure_window(target_url)
                log_fn(f"ensure-window -> {wid}")
                return {"window_id": wid, "url": target_url}

            if action == "verify-cookie":
                wid = window_id or ensure_window()
                has_token = verify_cookie(wid)
                log_fn(f"verify-cookie -> has_argus_token={has_token}")
                return {"window_id": wid, "has_argus_token": has_token}

            if action == "extract-cookie":
                wid = window_id or ensure_window()
                raw = extract_cookie(wid, port)
                cookies = parse_cookies(raw)
                argus_token = cookies.get("argus-token", "")
                result = {
                    "window_id": wid,
                    "cookie_names": sorted(cookies.keys()),
                    "has_argus_token": "argus-token" in cookies,
                    "argus_token": argus_token,
                    "raw_cookie": raw,
                }
                log_fn(f"extract-cookie -> has_argus_token={result['has_argus_token']} "
                       f"cookie_count={len(cookies)}")
                return result

            return {
                "error": "invalid_action",
                "message": f"action must be one of: ensure-window, verify-cookie, extract-cookie (got: {action})",
            }

        except FileNotFoundError as e:
            log_fn(f"argus_session FileNotFoundError: {e}")
            return {
                "error": "osascript_not_found",
                "message": "osascript 不可用,本工具仅支持 macOS",
            }
        except subprocess.TimeoutExpired as e:
            log_fn(f"argus_session timeout: {e}")
            return {
                "error": "timeout",
                "message": f"AppleScript 执行超时: {e}",
            }
        except RuntimeError as e:
            log_fn(f"argus_session RuntimeError: {e}")
            return {
                "error": "applescript_failed",
                "message": str(e),
            }
        except Exception as e:
            log_fn(f"argus_session error: {e}")
            return {
                "error": "unexpected",
                "message": f"{type(e).__name__}: {e}",
            }
