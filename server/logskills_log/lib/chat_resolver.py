"""chat_id reverse lookup for send_feishu_card.

通过用户原始问题反查 chat_id,支持 @Tom 候选池退化搜索。
改写自 my-skills send_feishu_card.py 的反查逻辑(只读参照)。
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Optional

from . import feishu_client


# 审计日志目录
DEFAULT_DEBUG_LOG_DIR = "/private/tmp/xh-log-lookup-route"


def resolve_chat_id(
    source_query: str,
    window_minutes: int = 15,
    debug_log_dir: str = DEFAULT_DEBUG_LOG_DIR,
    log_fn=None,
) -> dict[str, Any]:
    """通过用户原始问题反查 chat_id。

    反查顺序:
        1. 飞书消息搜索(混合搜索 + chat_type 路由)
        2. 0 命中时等待索引就绪重试
        3. 仍 0 命中用 @Tom 候选池 + 相似度退化搜索
        4. 多命中按最新有效消息选择

    返回:
        {"status": "resolved", "chat_id": "oc_xxx", "message_id": "om_xxx", "chat_type": "p2p"}
        或
        {"status": "unresolved", "reason": "..."}
    """
    if log_fn is None:
        log_fn = lambda msg: None

    _ensure_debug_dir(debug_log_dir)

    # 步骤 1: 精确搜索
    candidates = feishu_client.search_messages(
        query=source_query,
        chat_type=None,  # 混合搜索
        window_minutes=window_minutes,
        log_fn=log_fn,
    )

    _write_audit(debug_log_dir, "searches", {
        "phase": "exact_search",
        "query": source_query,
        "found_count": len(candidates),
        "candidates": [{"message_id": c["message_id"], "chat_id": c["chat_id"],
                         "chat_type": c["chat_type"]} for c in candidates[:10]],
    })

    if not candidates:
        # 步骤 2: 等待索引就绪重试
        log_fn("exact search 0 hit, waiting for index...")
        time.sleep(2)
        candidates = feishu_client.search_messages(
            query=source_query,
            window_minutes=window_minutes,
            log_fn=log_fn,
        )
        _write_audit(debug_log_dir, "searches", {
            "phase": "retry_after_wait",
            "found_count": len(candidates),
        })

    if not candidates:
        # 步骤 3: @Tom 候选池退化搜索
        log_fn("exact search still 0 hit, trying @Tom fallback")
        tom_candidates = feishu_client.search_messages(
            query="@Tom",
            window_minutes=window_minutes,
            log_fn=log_fn,
        )
        # 用相似度选择最接近的
        candidates = _fuzzy_select(tom_candidates, source_query)
        _write_audit(debug_log_dir, "fallback", {
            "phase": "tom_fallback",
            "tom_count": len(tom_candidates),
            "selected": len(candidates),
        })

    if not candidates:
        return {
            "status": "unresolved",
            "reason": "no matching chat found after exact + fallback search",
        }

    # 步骤 4: 多命中按最新有效消息选择
    # 优先级: p2p > group(群聊需 @Tom 校验)
    p2p_candidates = [c for c in candidates if c.get("chat_type") == "p2p"]
    selected_pool = p2p_candidates if p2p_candidates else candidates

    # 按时间倒序取最新
    selected_pool.sort(key=lambda c: c.get("create_time", ""), reverse=True)
    selected = selected_pool[0]

    _write_audit(debug_log_dir, "selection", {
        "selected_message_id": selected["message_id"],
        "selected_chat_id": selected["chat_id"],
        "chat_type": selected.get("chat_type"),
        "total_candidates": len(candidates),
    })

    return {
        "status": "resolved",
        "chat_id": selected["chat_id"],
        "message_id": selected["message_id"],
        "chat_type": selected.get("chat_type", ""),
    }


def get_default_chat_id() -> Optional[str]:
    """从环境变量获取默认私聊 chat_id(fallback)。"""
    return os.environ.get("WORKBUDDY_HOME_CHANNEL_CHAT_ID")


def _fuzzy_select(candidates: list[dict], query: str) -> list[dict]:
    """用简单相似度从候选池中选择最接近 query 的消息。"""
    if not candidates:
        return []
    query_lower = query.lower()
    query_words = set(query_lower.split())

    scored = []
    for c in candidates:
        content = c.get("content", "").lower()
        # 简单词重叠度
        content_words = set(content.split())
        overlap = len(query_words & content_words)
        scored.append((overlap, c))

    scored.sort(key=lambda x: x[0], reverse=True)
    # 只返回有重叠的
    return [c for score, c in scored if score > 0]


def _ensure_debug_dir(debug_log_dir: str) -> None:
    """确保审计日志目录存在。"""
    try:
        Path(debug_log_dir).mkdir(parents=True, exist_ok=True)
    except OSError:
        pass


def _write_audit(debug_log_dir: str, filename: str, data: dict) -> None:
    """写审计日志 JSON。"""
    try:
        path = Path(debug_log_dir) / f"{filename}.json"
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(data, ensure_ascii=False) + "\n")
    except OSError:
        pass
