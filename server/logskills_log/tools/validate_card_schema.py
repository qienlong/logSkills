"""MCP tool: validate_card_schema — validate Feishu card data schema.

独立校验工具(research R-001 从 send_feishu_card 拆分),不发送卡片。
供 smoke 测试和开发期调试使用。
"""

from __future__ import annotations

from typing import Any

from lib import feishu_card_schema


def register(mcp, log_fn) -> None:
    """注册 validate_card_schema 工具到 FastMCP。"""

    @mcp.tool()
    def validate_card_schema(data: dict[str, Any]) -> dict[str, Any]:
        """校验飞书卡片 data schema,不发送。

        Args:
            data: 待校验的卡片数据

        Returns:
            JSON,含 valid/errors/normalized_data
            - valid: bool,是否通过校验
            - errors: list[str],错误描述列表
            - normalized_data: dict,清理后的数据(只含允许字段)
        """
        log_fn(f"validate_card_schema called: keys={list(data.keys()) if isinstance(data, dict) else type(data).__name__}")
        return feishu_card_schema.validate(data)
