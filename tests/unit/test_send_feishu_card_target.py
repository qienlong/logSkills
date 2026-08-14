#!/usr/bin/env python3
"""Test: Feishu card send target resolution.

迁移自 my-skills/xh-smart/xh-log-lookup/tests/test_send_feishu_card_target.py(只读参照)。
测试 lib/chat_resolver.py 的 chat_id 反查逻辑。
T029 将填充真实反查样本。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_SERVER_DIR = Path(__file__).resolve().parents[2] / "server" / "logskills_log"
if str(_SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(_SERVER_DIR))

import pytest  # noqa: E402
from lib import chat_resolver  # noqa: E402


class TestFuzzySelect:
    """测试模糊选择逻辑。"""

    def test_empty_candidates_returns_empty(self):
        result = chat_resolver._fuzzy_select([], "query")
        assert result == []

    def test_selects_by_word_overlap(self):
        candidates = [
            {"content": "查一下订单异常", "chat_id": "oc_1"},
            {"content": "借款失败问题", "chat_id": "oc_2"},
        ]
        result = chat_resolver._fuzzy_select(candidates, "查一下订单异常")
        assert len(result) >= 1
        assert result[0]["chat_id"] == "oc_1"

    def test_no_overlap_returns_empty(self):
        candidates = [{"content": "完全无关的内容", "chat_id": "oc_1"}]
        result = chat_resolver._fuzzy_select(candidates, "查一下订单异常")
        assert result == []


class TestDefaultChatId:
    """测试默认 chat_id 获取。"""

    def test_returns_env_value(self, monkeypatch):
        monkeypatch.setenv("WORKBUDDY_HOME_CHANNEL_CHAT_ID", "oc_default_test")
        assert chat_resolver.get_default_chat_id() == "oc_default_test"

    def test_returns_none_when_env_missing(self, monkeypatch):
        monkeypatch.delenv("WORKBUDDY_HOME_CHANNEL_CHAT_ID", raising=False)
        assert chat_resolver.get_default_chat_id() is None


class TestAuditLog:
    """测试审计日志写入。"""

    def test_write_audit_creates_file(self, tmp_debug_log_dir):
        data = {"phase": "test", "found_count": 5}
        chat_resolver._write_audit(str(tmp_debug_log_dir), "test_audit", data)

        audit_file = tmp_debug_log_dir / "test_audit.json"
        assert audit_file.exists()
        content = audit_file.read_text(encoding="utf-8")
        assert "test" in content
        assert "found_count" in content

    def test_ensure_debug_dir_creates_dir(self, tmp_path):
        debug_dir = tmp_path / "new_debug_dir"
        chat_resolver._ensure_debug_dir(str(debug_dir))
        assert debug_dir.exists()


class TestResolveChatId:
    """测试 chat_id 反查(placeholder,T029 用 mock 飞书 API 替换)。

    MVP 阶段只测试结构,真实反查需要飞书凭证。
    """

    def test_resolve_returns_unresolved_when_no_candidates(self, monkeypatch, tmp_debug_log_dir):
        """无候选消息时返回 unresolved。"""
        # mock feishu_client.search_messages 返回空
        from lib import feishu_client
        monkeypatch.setattr(feishu_client, "search_messages", lambda **kwargs: [])
        monkeypatch.setattr(feishu_client, "_get_tenant_access_token", lambda log_fn=None: "fake_token")

        result = chat_resolver.resolve_chat_id(
            source_query="test query",
            window_minutes=1,
            debug_log_dir=str(tmp_debug_log_dir),
        )
        assert result["status"] == "unresolved"
