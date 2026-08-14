#!/usr/bin/env python3
"""Test: Feishu card data schema validation.

迁移自 my-skills/xh-smart/xh-log-lookup/tests/test_send_feishu_card_data_schema.py(只读参照)。
测试 lib/feishu_card_schema.py 的 validate 函数。
"""

from __future__ import annotations

import sys
from pathlib import Path

_SERVER_DIR = Path(__file__).resolve().parents[2] / "server" / "logskills_log"
if str(_SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(_SERVER_DIR))

import pytest  # noqa: E402
from lib import feishu_card_schema  # noqa: E402


class TestValidSchema:
    """符合 schema 的卡片数据应通过校验。"""

    def test_valid_schema_passes(self, sample_feishu_card_data):
        """完整的 5 字段卡片应通过。"""
        result = feishu_card_schema.validate(sample_feishu_card_data)
        assert result["valid"] is True
        assert result["errors"] == []
        assert "summary_fields" in result["normalized_data"]

    def test_call_chain_cls_style_fields_pass(self):
        """CLS 原生字段(timestamp/serviceName/level/traceId/message)的 call_chain 应通过。"""
        data = {
            "log_count": 1,
            "call_chain": [
                {
                    "timestamp": "2026-07-20 16:48:14",
                    "serviceName": "order",
                    "level": "WARN",
                    "traceId": "20f1224f851f4050b50d49a1f5d3eb31",
                    "message": "客户调额后可用额度不足",
                }
            ],
        }
        result = feishu_card_schema.validate(data)
        assert result["valid"] is True

    def test_log_count_zero_without_content_passes(self):
        """log_count=0 且无内容字段时应通过(渲染"无匹配日志")。"""
        result = feishu_card_schema.validate({"log_count": 0})
        assert result["valid"] is True


class TestForbiddenFields:
    """禁止字段应被拒绝。"""

    def test_summary_field_rejected(self):
        result = feishu_card_schema.validate({"summary": "不应使用此字段"})
        assert result["valid"] is False
        assert any("summary" in e for e in result["errors"])

    def test_time_range_field_rejected(self):
        result = feishu_card_schema.validate({"time_range": "now-1h,now"})
        assert result["valid"] is False
        assert any("time_range" in e for e in result["errors"])

    def test_total_logs_field_rejected(self):
        result = feishu_card_schema.validate({"total_logs": 100})
        assert result["valid"] is False
        assert any("total_logs" in e for e in result["errors"])

    def test_error_breakdown_field_rejected(self):
        result = feishu_card_schema.validate({"error_breakdown": {}})
        assert result["valid"] is False
        assert any("error_breakdown" in e for e in result["errors"])

    def test_root_cause_field_rejected(self):
        result = feishu_card_schema.validate({"root_cause": "NPE"})
        assert result["valid"] is False
        assert any("root_cause" in e for e in result["errors"])


class TestTypeValidation:
    """字段类型校验。"""

    def test_summary_fields_must_be_list(self):
        result = feishu_card_schema.validate({"summary_fields": "not a list"})
        assert result["valid"] is False
        assert any("summary_fields" in e for e in result["errors"])

    def test_summary_fields_item_must_have_label_and_value(self):
        result = feishu_card_schema.validate({"summary_fields": [{"label": "x"}]})  # 缺 value
        assert result["valid"] is False

    def test_call_chain_must_be_non_empty_list(self):
        result = feishu_card_schema.validate({"call_chain": []})
        assert result["valid"] is False

    def test_log_count_must_be_int(self):
        result = feishu_card_schema.validate({"log_count": "100"})
        assert result["valid"] is False

    def test_log_count_must_be_non_negative(self):
        result = feishu_card_schema.validate({"log_count": -1})
        assert result["valid"] is False

    def test_table_data_must_have_headers_and_rows(self):
        result = feishu_card_schema.validate({"table_data": [{"headers": ["a"]}]})  # 缺 rows
        assert result["valid"] is False

    def test_analysis_must_be_string(self):
        result = feishu_card_schema.validate({"analysis": 123})
        assert result["valid"] is False


class TestContentRequirement:
    """log_count > 0 时必须提供内容字段。"""

    def test_log_count_positive_without_content_fails(self):
        result = feishu_card_schema.validate({"log_count": 10})
        assert result["valid"] is False
        assert any("至少提供" in e for e in result["errors"])

    def test_log_count_positive_with_summary_fields_passes(self):
        result = feishu_card_schema.validate({
            "log_count": 10,
            "summary_fields": [{"label": "total", "value": "10"}],
        })
        assert result["valid"] is True


class TestUnknownFields:
    """未知字段应被拒绝。"""

    def test_unknown_top_key_rejected(self):
        result = feishu_card_schema.validate({"unknown_field": "value"})
        assert result["valid"] is False
        assert any("unknown_field" in e for e in result["errors"])
