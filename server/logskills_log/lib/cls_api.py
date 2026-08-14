"""CLS HTTP API client.

封装腾讯云 CLS 日志服务的内部 HTTP API,支持中文查询、结构化日志返回、完整性字段。
改写自 my-skills/xh-smart/xh-log-lookup/scripts/cls_query.py 的 API 路径(只读参照)。
"""

from __future__ import annotations

import base64
import json
import os
import ssl
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from typing import Any, Optional
from urllib.parse import quote


# CLS topic 配置(宪法原则 IV:凭证从 ~/.hermes/.env 读取)
TOPICS = {
    "prod": {
        "topic_id": os.environ.get("CLS_TOPIC_ID_PROD", "f6748b3a-8ab8-4191-b848-cb90b1598901"),
        "name": "logsvr-prod",
        "default_time": "now-7d,now",
        "expanded_time": "now-30d,now",
    },
    "test": {
        "topic_id": os.environ.get("CLS_TOPIC_ID_TEST", "1f92a7ca-cf46-4f4f-92dd-72c5df5910dc"),
        "name": "logsvr-test-standard-lowfreq",
        "default_time": "now-1d,now",
        "expanded_time": "now-7d,now",
    },
}

BASE_URL = "https://datasight-1300455117.internal.clsconsole.tencent-cloud.com/cls/search"
API_URL = "https://datasight-1300455117.internal.clsconsole.tencent-cloud.com/api/cls?i=cls/SearchLog&uin=100034610027"


def build_cls_url(query: str, env: str, time_range: str) -> str:
    """构造 CLS 浏览器 fallback URL(含 topic_id/time/queryBase64)。"""
    topic_id = TOPICS[env]["topic_id"]
    b64 = quote(base64.b64encode(query.encode("utf-8")).decode("ascii"), safe="")
    return f"{BASE_URL}?region=ap-beijing&topic_id={topic_id}&time={time_range}&queryBase64={b64}"


def query_api(
    query: str,
    env: str = "prod",
    time_range: Optional[str] = None,
    api_limit: int = 500,
    log_fn=None,
) -> dict[str, Any]:
    """通过 CLS 内部 HTTP API 查询日志。

    返回结构:
        {
            "source": "api",
            "logs": [...],
            "output_path": "/tmp/cls_output_xxx.txt",
            "loaded_count": N,
            "log_count": M,
            "is_complete": bool,
            "has_more": bool,
            "fallback_method": None,
            "cls_url": "...",
        }

    失败时返回:
        {"source": "api_failed", "error": "...", "fallback_method": "workbuddy", "cls_url": "..."}
    """
    if log_fn is None:
        log_fn = lambda msg: None

    topic = TOPICS.get(env)
    if not topic:
        return {"source": "api_failed", "error": f"invalid env: {env}", "fallback_method": "workbuddy"}

    if time_range is None:
        time_range = topic["default_time"]

    cls_url = build_cls_url(query, env, time_range)

    # CLS API payload(参照 my-skills cls_query.py:433-451 的嵌套结构)
    from_ts_ms = int(_parse_time_start(time_range) * 1000)
    to_ts_ms = int(datetime.now().timestamp() * 1000)
    payload = {
        "service": "cls",
        "region": "ap-beijing",
        "action": "SearchLog",
        "version": "2020-10-16",
        "data": {
            "Query": query,
            "SamplingRate": 1,
            "From": from_ts_ms,
            "To": to_ts_ms,
            "QueryOptimize": 0,
            "SyntaxRule": 1,
            "Limit": api_limit,
            "Sort": "desc",
            "HighLight": True,
            "TopicId": topic["topic_id"],
            "UseNewAnalysis": True,
        },
    }

    log_fn(f"CLS API query: env={env} query={query!r} limit={api_limit} from={from_ts_ms} to={to_ts_ms}")

    # CLS 内部域名(internal.clsconsole.tencent-cloud.com)使用企业内部 CA,
    # Python 默认 SSL 验证会失败,用 unverified context 绕过(内网环境可接受)
    ssl_ctx = ssl._create_unverified_context()

    try:
        req_data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            API_URL,
            data=req_data,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "logskills-log/1.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30, context=ssl_ctx) as resp:
            raw = resp.read().decode("utf-8")
        data = json.loads(raw)
    except urllib.error.URLError as e:
        log_fn(f"CLS API URLError: {e}")
        return {
            "source": "api_failed",
            "error": f"URLError: {e.reason}",
            "fallback_method": "workbuddy",
            "cls_url": cls_url,
        }
    except json.JSONDecodeError as e:
        log_fn(f"CLS API JSONDecodeError: {e}")
        return {
            "source": "api_failed",
            "error": f"JSONDecodeError: {e}",
            "fallback_method": "workbuddy",
            "cls_url": cls_url,
        }
    except Exception as e:
        log_fn(f"CLS API error: {e}")
        return {
            "source": "api_failed",
            "error": str(e),
            "fallback_method": "workbuddy",
            "cls_url": cls_url,
        }

    # 解析 CLS API 返回(参照 my-skills cls_query.py:376-414)
    response_data = data.get("Response", {})
    logs = _parse_cls_logs(response_data)
    log_count, total_count_available = _pick_total_count(response_data, len(logs))
    list_over = response_data.get("ListOver", True)
    loaded_count = len(logs)
    # is_complete: 有 TotalCount 时按数值判断,否则用 ListOver
    is_complete = (log_count <= loaded_count) if total_count_available else bool(list_over)
    has_more = log_count > loaded_count or not list_over

    # 写输出文件
    output_path = f"/tmp/cls_output_{int(time.time())}.txt"
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            for log in logs:
                f.write(json.dumps(log, ensure_ascii=False) + "\n")
    except IOError as e:
        log_fn(f"write output_path failed: {e}")
        output_path = None

    return {
        "source": "api",
        "logs": logs,
        "output_path": output_path,
        "loaded_count": loaded_count,
        "log_count": log_count,
        "is_complete": is_complete,
        "has_more": has_more,
        "fallback_method": None,
        "cls_url": cls_url,
        "services": list({log.get("serviceName", "") for log in logs if log.get("serviceName")}),
        "contracts": _extract_contracts(logs),
    }


def _parse_time_start(time_range: str) -> float:
    """解析 CLS 时间范围格式 'now-7d,now' / 'now-1d,now' 等,返回起始时间戳(秒)。"""
    if not time_range or time_range == "now":
        return (datetime.now() - timedelta(days=7)).timestamp()
    if time_range.startswith("now-"):
        parts = time_range[4:].split(",")
        duration_str = parts[0]
        # 解析 "7d" / "1d" / "30d" / "1h" 等
        try:
            if duration_str.endswith("d"):
                days = int(duration_str[:-1])
                return (datetime.now() - timedelta(days=days)).timestamp()
            elif duration_str.endswith("h"):
                hours = int(duration_str[:-1])
                return (datetime.now() - timedelta(hours=hours)).timestamp()
            elif duration_str.endswith("m"):
                minutes = int(duration_str[:-1])
                return (datetime.now() - timedelta(minutes=minutes)).timestamp()
        except ValueError:
            pass
    return (datetime.now() - timedelta(days=7)).timestamp()


def _parse_cls_logs(response_data: dict) -> list[dict]:
    """解析 CLS API Response 内层,从 Results[].LogJson 二次解析日志。

    参照 my-skills cls_query.py:376-414。response_data 应为 data["Response"]。
    """
    results = []
    raw_logs = response_data.get("Results", [])
    if not isinstance(raw_logs, list):
        return results

    for item in raw_logs:
        if not isinstance(item, dict):
            continue

        # 时间戳:CLS 返回毫秒级
        timestamp_ms = item.get("Time", 0) or 0
        if timestamp_ms:
            try:
                ts = datetime.fromtimestamp(int(timestamp_ms) / 1000).strftime("%Y-%m-%d %H:%M:%S")
                ts += f".{int(timestamp_ms) % 1000:03d}"
            except (ValueError, OSError):
                ts = str(timestamp_ms)
        else:
            ts = ""

        # LogJson 是 JSON 字符串,需二次解析
        raw_log_json = item.get("LogJson", "")
        try:
            log_json = json.loads(raw_log_json) if isinstance(raw_log_json, str) else raw_log_json
        except (json.JSONDecodeError, TypeError):
            log_json = raw_log_json if isinstance(raw_log_json, dict) else {}

        log_entry = {
            "timestamp": ts,
            "timestamp_ms": timestamp_ms,
            "serviceName": _extract_field(log_json, "serviceName", "service_name", "service", "app"),
            "level": _extract_field(log_json, "level", "log_level", default="INFO"),
            "message": _extract_field(log_json, "message", "content", "log", "msg", default=""),
            "traceId": _extract_field(log_json, "traceId", "trace_id", "requestId", "request_id"),
            "source": item.get("TopicName", ""),
            "host": item.get("Source", ""),
        }
        # 保留原始 LogJson 解析结果中的其他字段
        if isinstance(log_json, dict):
            for k, v in log_json.items():
                if k not in log_entry:
                    log_entry[k] = v
        # 高亮信息
        highlights = item.get("HighLights", [])
        if highlights:
            log_entry["highlight"] = "; ".join(str(h) for h in highlights)
        results.append(log_entry)

    return results


def _extract_field(log_json: Any, *keys, default="") -> Any:
    """从 log_json(可能为 dict/str/None)按优先级 keys 提取字段。"""
    if not isinstance(log_json, dict):
        return default
    for k in keys:
        v = log_json.get(k)
        if v:
            return v
    return default


def _pick_total_count(response_data: dict, loaded_count: int) -> tuple[int, bool]:
    """从 CLS Response 提取总日志数,返回 (count, available)。"""
    count_keys = ("TotalCount", "Total", "Count", "LogCount")
    for key in count_keys:
        value = response_data.get(key)
        if isinstance(value, int):
            return value, True
        if isinstance(value, str) and value.isdigit():
            return int(value), True
    return loaded_count, False


def _extract_contracts(logs: list[dict]) -> list[str]:
    """从日志中提取合同号(CK/CS 前缀)。"""
    contracts = set()
    import re
    pattern = re.compile(r"\b(CK|CS)\d{6,}\b")
    for log in logs:
        msg = log.get("message", "")
        for match in pattern.finditer(msg):
            contracts.add(match.group())
    return sorted(contracts)
