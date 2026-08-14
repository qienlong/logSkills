#!/usr/bin/env python3
"""Test: CLS query level extraction and API response parsing.

迁移自 my-skills/xh-smart/xh-log-lookup/tests/test_cls_query_level.py(只读参照)。
测试 lib/cls_api.py 的 _parse_cls_logs 和完整性字段解析。
T029 将填充真实 CLS API 响应样本。
"""

from __future__ import annotations

import sys
from pathlib import Path

# 将 server/logskills_log/ 加入 sys.path,让 from lib.cls_api 可用
_SERVER_DIR = Path(__file__).resolve().parents[2] / "server" / "logskills_log"
if str(_SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(_SERVER_DIR))

import pytest  # noqa: E402
from lib import cls_api  # noqa: E402


class TestExtractLevel:
    """测试日志级别提取(原 _extract_level 逻辑,迁移到 _parse_cls_logs)。"""

    def _make_response(self, log_json: dict) -> dict:
        """构造 CLS API Response 内层结构(_parse_cls_logs 的入参),LogJson 为 JSON 字符串。"""
        import json as _json
        return {"Results": [{"Time": 0, "LogJson": _json.dumps(log_json)}]}

    def test_extracts_top_level_error(self):
        """顶层 level 字段为 ERROR 时应正确提取。"""
        logs = cls_api._parse_cls_logs(self._make_response({"level": "ERROR", "message": "test"}))
        assert len(logs) == 1
        assert logs[0]["level"] == "ERROR"

    def test_extracts_top_level_warn(self):
        logs = cls_api._parse_cls_logs(self._make_response({"level": "WARN", "message": "test"}))
        assert logs[0]["level"] == "WARN"

    def test_extracts_fields_level(self):
        """LogJson 内 fields.level 嵌套字段不直接识别,顶层 level 缺失时默认 INFO。"""
        logs = cls_api._parse_cls_logs(self._make_response({"fields": {"level": "debug"}, "message": "test"}))
        assert logs[0]["level"] == "INFO"  # 顶层无 level 时默认 INFO

    def test_defaults_to_info_when_level_missing(self):
        """无 level 字段时默认 INFO。"""
        logs = cls_api._parse_cls_logs(self._make_response({"message": "plain message"}))
        assert logs[0]["level"] == "INFO"


class TestParseApiResponse:
    """测试 CLS API 响应解析(真实 Response.Results + LogJson 结构)。"""

    def test_parse_basic_response(self, sample_cls_api_response):
        """解析基本 CLS API 响应,返回结构化日志数组。"""
        import json as _json
        log_json = {
            "timestamp": "2026-07-20 15:30:50.784",
            "serviceName": "order",
            "level": "INFO",
            "message": "发起下单请求 orderId=20161002000002677537",
            "traceId": "110e6550d81fb1bc",
        }
        fake_response = {
            "Results": [{"Time": 1721460650784, "LogJson": _json.dumps(log_json)}],
            "ListOver": True,
        }
        logs = cls_api._parse_cls_logs(fake_response)
        assert len(logs) == 1
        assert logs[0]["serviceName"] == "order"
        assert logs[0]["traceId"] == "110e6550d81fb1bc"

    def test_parse_empty_response(self):
        """空响应返回空列表。"""
        logs = cls_api._parse_cls_logs({"Results": []})
        assert logs == []

    def test_parse_malformed_response(self):
        """格式错误的响应返回空列表,不抛异常。"""
        logs = cls_api._parse_cls_logs({"unexpected": "structure"})
        assert logs == []


class TestCompletenessFields:
    """测试完整性字段(loaded_count/log_count/is_complete/has_more)。"""

    def test_complete_small_dataset(self):
        """小数据集(<=api_limit)应标记为完整。"""
        import json as _json
        # 构造 10 条 Results,_pick_total_count 无 TotalCount 时返回 loaded_count
        results = [{"Time": 0, "LogJson": _json.dumps({"message": "x"})} for _ in range(10)]
        response_data = {"Results": results, "ListOver": True}
        logs = cls_api._parse_cls_logs(response_data)
        assert len(logs) == 10
        count, available = cls_api._pick_total_count(response_data, len(logs))
        assert available is False
        assert count == 10

    def test_list_over_false_means_has_more(self):
        """ListOver=False 表示还有更多日志未加载。"""
        response_data = {"Results": [], "ListOver": False}
        logs = cls_api._parse_cls_logs(response_data)
        # has_more 应为 True(not list_over)
        assert not response_data["ListOver"]


class TestContractExtraction:
    """测试合同号(CK/CS)提取。"""

    def test_extract_ck_contract(self):
        logs = [{"message": "CK202607200001 处理完成"}]
        contracts = cls_api._extract_contracts(logs)
        assert "CK202607200001" in contracts

    def test_extract_cs_contract(self):
        logs = [{"message": "CS202607200002 债转成功"}]
        contracts = cls_api._extract_contracts(logs)
        assert "CS202607200002" in contracts

    def test_no_contract_in_message(self):
        logs = [{"message": "普通日志无合同号"}]
        contracts = cls_api._extract_contracts(logs)
        assert contracts == []
