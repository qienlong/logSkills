"""Feishu card data schema validation.

校验飞书卡片 data 字段是否符合 send_feishu_card 工具的 schema 契约。
改写自 my-skills SKILL.md 的「send_feishu_card.py --data schema 强制契约」。
"""

from __future__ import annotations

from typing import Any


# 顶层允许的字段(违反则拒收)
ALLOWED_TOP_KEYS = frozenset({
    "summary_fields",
    "call_chain",
    "log_count",
    "table_data",
    "analysis",
})

# 顶层禁止的字段(历史遗留,迁移时需改写)
FORBIDDEN_TOP_KEYS = frozenset({
    "summary",
    "time_range",
    "total_logs",
    "error_breakdown",
    "root_cause",
})


def validate(data: Any) -> dict[str, Any]:
    """校验卡片 data schema。

    返回:
        {
            "valid": bool,
            "errors": [str, ...],
            "normalized_data": dict  # 清理后的数据(只含允许字段)
        }
    """
    errors: list[str] = []
    normalized: dict[str, Any] = {}

    if not isinstance(data, dict):
        return {
            "valid": False,
            "errors": [f"data must be a dict, got {type(data).__name__}"],
            "normalized_data": {},
        }

    # 1. 检查禁止字段
    for key in data:
        if key in FORBIDDEN_TOP_KEYS:
            errors.append(
                f"顶层字段 {key!r} 不允许,请用 "
                f"{_suggest_alternative(key)} 替代"
            )

    # 2. 检查未知字段(非允许非禁止)
    for key in data:
        if key not in ALLOWED_TOP_KEYS and key not in FORBIDDEN_TOP_KEYS:
            errors.append(f"顶层字段 {key!r} 未识别,只允许 {sorted(ALLOWED_TOP_KEYS)}")

    # 3. 校验 allowed 字段的类型
    if "summary_fields" in data:
        err = _validate_summary_fields(data["summary_fields"])
        if err:
            errors.append(err)
        else:
            normalized["summary_fields"] = data["summary_fields"]

    if "call_chain" in data:
        err = _validate_call_chain(data["call_chain"])
        if err:
            errors.append(err)
        else:
            normalized["call_chain"] = data["call_chain"]

    if "log_count" in data:
        err = _validate_log_count(data["log_count"])
        if err:
            errors.append(err)
        else:
            normalized["log_count"] = data["log_count"]

    if "table_data" in data:
        err = _validate_table_data(data["table_data"])
        if err:
            errors.append(err)
        else:
            normalized["table_data"] = data["table_data"]

    if "analysis" in data:
        err = _validate_analysis(data["analysis"])
        if err:
            errors.append(err)
        else:
            normalized["analysis"] = data["analysis"]

    # 4. 检查 log_count > 0 时至少提供一个内容字段
    log_count = data.get("log_count", 0)
    if isinstance(log_count, int) and log_count > 0:
        content_keys = {"summary_fields", "call_chain", "table_data", "analysis"}
        if not content_keys.intersection(normalized.keys()):
            errors.append(
                f"log_count={log_count} > 0 时至少提供 "
                f"{sorted(content_keys)} 之一"
            )

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "normalized_data": normalized,
    }


def _suggest_alternative(forbidden_key: str) -> str:
    """对禁止字段给出替代建议。"""
    mapping = {
        "summary": "summary_fields",
        "time_range": "summary_fields(label=time_range)",
        "total_logs": "log_count",
        "error_breakdown": "table_data 或 analysis",
        "root_cause": "analysis",
    }
    return mapping.get(forbidden_key, "summary_fields/call_chain/table_data/analysis")


def _validate_summary_fields(value: Any) -> str | None:
    if not isinstance(value, list):
        return f"summary_fields 必须是 list,got {type(value).__name__}"
    for i, item in enumerate(value):
        if not isinstance(item, dict):
            return f"summary_fields[{i}] 必须是 dict,got {type(item).__name__}"
        if "label" not in item or "value" not in item:
            return f"summary_fields[{i}] 必须含 label 和 value 字段"
    return None


def _validate_call_chain(value: Any) -> str | None:
    if not isinstance(value, list):
        return f"call_chain 必须是 list,got {type(value).__name__}"
    # 允许空列表(调用方可选择不传或传空列表)
    # if len(value) == 0:
    #     return "call_chain 不能为空列表"
    for i, item in enumerate(value):
        if not isinstance(item, dict):
            return f"call_chain[{i}] 必须是 dict,got {type(item).__name__}"
    return None


def _validate_log_count(value: Any) -> str | None:
    if not isinstance(value, int) or isinstance(value, bool):
        return f"log_count 必须是整数,got {type(value).__name__}"
    if value < 0:
        return f"log_count 必须 >= 0,got {value}"
    return None


def _validate_table_data(value: Any) -> str | None:
    if not isinstance(value, list):
        return f"table_data 必须是 list,got {type(value).__name__}"
    for i, item in enumerate(value):
        if not isinstance(item, dict):
            return f"table_data[{i}] 必须是 dict,got {type(item).__name__}"
        if "headers" not in item or "rows" not in item:
            return f"table_data[{i}] 必须含 headers 和 rows 字段"
        if not isinstance(item["headers"], list):
            return f"table_data[{i}].headers 必须是 list"
        if not isinstance(item["rows"], list):
            return f"table_data[{i}].rows 必须是 list[list]"
        for j, row in enumerate(item["rows"]):
            if not isinstance(row, list):
                return f"table_data[{i}].rows[{j}] 必须是 list"
    return None


def _validate_analysis(value: Any) -> str | None:
    if not isinstance(value, str):
        return f"analysis 必须是 string,got {type(value).__name__}"
    return None
