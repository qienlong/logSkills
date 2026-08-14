"""Feishu OpenAPI client.

封装飞书 OpenAPI 的卡片发送、消息搜索、消息 mget 能力。
凭证从 ~/.hermes/.env 读取(宪法原则 IV)。
"""

from __future__ import annotations

import json
import os
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Optional

import certifi

FEISHU_BASE = "https://open.feishu.cn/open-apis"

# 创建 SSL context，使用 certifi 提供的 CA 证书
_SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())


def _get_credentials() -> dict[str, str]:
    """从环境变量读取飞书凭证。"""
    return {
        "app_id": os.environ.get("FEISHU_APP_ID", ""),
        "app_secret": os.environ.get("FEISHU_APP_SECRET", ""),
        "bot_user_id": os.environ.get("FEISHU_BOT_USER_ID", ""),
    }


def _get_tenant_access_token(log_fn=None) -> str:
    """获取飞书 tenant_access_token。"""
    if log_fn is None:
        log_fn = lambda msg: None

    creds = _get_credentials()
    if not creds["app_id"] or not creds["app_secret"]:
        raise ValueError("FEISHU_APP_ID / FEISHU_APP_SECRET 未配置,请检查 ~/.hermes/.env")

    url = f"{FEISHU_BASE}/auth/v3/tenant_access_token/internal"
    payload = json.dumps({
        "app_id": creds["app_id"],
        "app_secret": creds["app_secret"],
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=10, context=_SSL_CONTEXT) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("code") != 0:
            raise ValueError(f"feishu auth failed: {data.get('msg', 'unknown')}")
        token = data["tenant_access_token"]
        log_fn(f"got tenant_access_token (len={len(token)})")
        return token
    except urllib.error.URLError as e:
        raise ValueError(f"feishu auth URLError: {e.reason}")


def send_card(
    chat_id: str,
    title: str,
    color: str,
    data: dict[str, Any],
    at_sender: bool = False,
    log_fn=None,
) -> dict[str, Any]:
    """发送飞书卡片到指定 chat_id。

    返回:
        {"status": "sent", "message_id": "om_xxx", "chat_id": "oc_xxx"}
        或
        {"status": "failed", "error": "..."}
    """
    if log_fn is None:
        log_fn = lambda msg: None

    try:
        token = _get_tenant_access_token(log_fn)
    except ValueError as e:
        return {"status": "failed", "error": str(e)}

    # 构造卡片
    card = _build_card(title, color, data, at_sender)

    url = f"{FEISHU_BASE}/im/v1/messages?receive_id_type=chat_id"
    payload = json.dumps({
        "receive_id": chat_id,
        "msg_type": "interactive",
        "content": json.dumps(card, ensure_ascii=False),
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=10, context=_SSL_CONTEXT) as resp:
            resp_data = json.loads(resp.read().decode("utf-8"))
        if resp_data.get("code") != 0:
            return {
                "status": "failed",
                "error": f"feishu send failed: {resp_data.get('msg', 'unknown')}",
            }
        message_id = resp_data.get("data", {}).get("message_id", "")
        log_fn(f"card sent: chat_id={chat_id} message_id={message_id}")
        return {
            "status": "sent",
            "message_id": message_id,
            "chat_id": chat_id,
        }
    except urllib.error.URLError as e:
        return {"status": "failed", "error": f"feishu send URLError: {e.reason}"}


def search_messages(
    query: str,
    chat_type: Optional[str] = None,
    window_minutes: int = 15,
    log_fn=None,
) -> list[dict[str, Any]]:
    """搜索飞书消息(用于 chat_id 反查)。

    返回匹配的消息列表,每条含 message_id/chat_id/chat_type/sender/content。
    """
    if log_fn is None:
        log_fn = lambda msg: None

    try:
        token = _get_tenant_access_token(log_fn)
    except ValueError as e:
        log_fn(f"search_messages auth failed: {e}")
        return []

    # 飞书消息搜索 API
    url = f"{FEISHU_BASE}/im/v1/messages/search"
    params = {
        "query": query,
        "chat_type": chat_type or "all",
        "message_type": "text",
    }

    # 时间窗口
    now_ms = int(time.time() * 1000)
    params["start_time"] = str(now_ms - window_minutes * 60 * 1000)
    params["end_time"] = str(now_ms)

    # URL 编码查询参数，避免控制字符错误
    encoded_params = []
    for k, v in params.items():
        # 对参数值进行 URL 编码
        encoded_key = urllib.parse.quote(str(k), safe='')
        encoded_value = urllib.parse.quote(str(v), safe='')
        encoded_params.append(f"{encoded_key}={encoded_value}")
    
    url_with_params = f"{url}?{'&'.join(encoded_params)}"

    req = urllib.request.Request(
        url_with_params,
        headers={
            "Authorization": f"Bearer {token}",
        },
        method="GET",
    )

    try:
        with urllib.request.urlopen(req, timeout=15, context=_SSL_CONTEXT) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("code") != 0:
            log_fn(f"search_messages failed: {data.get('msg')}")
            return []

        items = data.get("data", {}).get("items", [])
        results = []
        for item in items:
            results.append({
                "message_id": item.get("message_id", ""),
                "chat_id": item.get("chat_id", ""),
                "chat_type": item.get("chat_type", ""),
                "sender_id": item.get("sender", {}).get("id", ""),
                "content": item.get("body", {}).get("content", ""),
                "create_time": item.get("create_time", ""),
            })
        log_fn(f"search_messages: query={query!r} found={len(results)}")
        return results
    except urllib.error.URLError as e:
        log_fn(f"search_messages URLError: {e.reason}")
        return []


def mget_messages(message_ids: list[str], log_fn=None) -> list[dict[str, Any]]:
    """批量获取飞书消息详情。"""
    if not message_ids:
        return []

    if log_fn is None:
        log_fn = lambda msg: None

    try:
        token = _get_tenant_access_token(log_fn)
    except ValueError as e:
        log_fn(f"mget_messages auth failed: {e}")
        return []

    url = f"{FEISHU_BASE}/im/v1/messages/batch_get"
    payload = json.dumps({"message_ids": message_ids}).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=10, context=_SSL_CONTEXT) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("code") != 0:
            return []
        items = data.get("data", {}).get("items", [])
        return [
            {
                "message_id": item.get("message_id", ""),
                "chat_id": item.get("chat_id", ""),
                "content": item.get("body", {}).get("content", ""),
            }
            for item in items
        ]
    except urllib.error.URLError:
        return []


def _build_card(
    title: str,
    color: str,
    data: dict[str, Any],
    at_sender: bool = False,
) -> dict[str, Any]:
    """构造飞书卡片 JSON(native 格式)。

    支持的 color: blue/green/yellow/red/grey
    """
    color_map = {
        "blue": "blue",
        "green": "green",
        "yellow": "yellow",
        "red": "red",
        "grey": "grey",
    }
    template = color_map.get(color, "blue")

    elements: list[dict[str, Any]] = []

    # summary_fields → 键值对
    if "summary_fields" in data:
        for field in data["summary_fields"]:
            elements.append({
                "tag": "div",
                "text": {
                    "tag": "lark_md",
                    "content": f"**{field.get('label', '')}**: {field.get('value', '')}",
                },
            })

    # call_chain → 表格或列表
    if "call_chain" in data and data["call_chain"]:
        chain = data["call_chain"]
        # 如果所有日志都有 timestamp/serviceName/level,用表格
        if all("timestamp" in c and "serviceName" in c for c in chain):
            headers = ["时间", "服务", "级别", "内容"]
            rows = []
            for c in chain:
                rows.append([
                    str(c.get("timestamp", "")),
                    str(c.get("serviceName", "")),
                    str(c.get("level", "")),
                    str(c.get("message", c.get("content", ""))),
                ])
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": "**调用链:**"},
            })
            elements.append({
                "tag": "column_set",
                "columns": [
                    {"tag": "column", "elements": [{"tag": "div", "text": {"tag": "plain_text", "content": h}}],
                     "width": "weighted", "weight": 1}
                    for h in headers
                ],
            })
            for row in rows:
                elements.append({
                    "tag": "column_set",
                    "columns": [
                        {"tag": "column", "elements": [{"tag": "div", "text": {"tag": "plain_text", "content": c}}],
                         "width": "weighted", "weight": 1}
                        for c in row
                    ],
                })
        else:
            # 列表形式
            for c in chain:
                elements.append({
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": f"- `{c.get('timestamp', '')}` **{c.get('serviceName', '')}** {c.get('level', '')}: {c.get('message', c.get('content', ''))}",
                    },
                })

    # table_data → 表格
    if "table_data" in data:
        for table in data["table_data"]:
            headers = table.get("headers", [])
            rows = table.get("rows", [])
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": "**数据表:**"},
            })
            for row in rows:
                elements.append({
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": " | ".join(str(c) for c in row),
                    },
                })

    # analysis → 文本
    if "analysis" in data:
        elements.append({
            "tag": "div",
            "text": {"tag": "lark_md", "content": f"**分析:**\\n{data['analysis']}"},
        })

    # log_count = 0 时显示无匹配
    if data.get("log_count", 0) == 0 and not elements:
        elements.append({
            "tag": "div",
            "text": {"tag": "lark_md", "content": "无匹配日志"},
        })

    card = {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": title},
            "template": template,
        },
        "elements": elements,
    }

    return card
