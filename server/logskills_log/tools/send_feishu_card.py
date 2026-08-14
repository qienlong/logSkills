"""MCP tool: send_feishu_card — send Feishu interactive card.

改写自 my-skills/xh-smart/xh-log-lookup/scripts/send_feishu_card.py(1702 行,只读参照)。
拆分出 validate_card_schema 工具(research R-001),本工具只负责发送。
"""

from __future__ import annotations

import sys
from typing import Any, Optional

from lib import feishu_card_schema, feishu_client, chat_resolver


def register(mcp, log_fn) -> None:
    """注册 send_feishu_card 工具到 FastMCP。"""

    @mcp.tool()
    def send_feishu_card(
        title: str,
        color: str,
        data: dict[str, Any],
        chat: Optional[str] = None,
        source_query: Optional[str] = None,
        resolve_chat: bool = False,
        at_sender: bool = False,
        quiet_success: bool = False,
        debug_log_dir: str = "/private/tmp/xh-log-lookup-route",
        window_minutes: int = 15,
    ) -> dict[str, Any]:
        """发送飞书卡片到指定会话。

        退出码语义(宪法原则 II 护栏):
            - exit_code=0 (status=sent): 卡片已发送,调用方应静默
            - exit_code!=0 (status=failed/unresolved): 调用方应输出纯文本 fallback

        Args:
            title: 卡片标题
            color: 卡片颜色,'blue'/'green'/'yellow'/'red'/'grey'
            data: 卡片数据,符合 feishu_card_schema(顶层只允许 summary_fields/
                  call_chain/log_count/table_data/analysis)
            chat: 显式指定 chat_id(优先级最高)
            source_query: 用户原始问题,用于反查 chat_id
            resolve_chat: 启用 chat_id 反查
            at_sender: @ 提问者(群聊)
            quiet_success: 成功时 stdout 为空
            debug_log_dir: 审计日志目录
            window_minutes: 反查时间窗口(分钟)

        Returns:
            JSON,含 status/message_id/chat_id/exit_code
        """
        log_fn(f"send_feishu_card called: title={title!r} color={color} chat={chat} resolve_chat={resolve_chat}")

        # 1. 校验 schema(违反则拒收)
        validation = feishu_card_schema.validate(data)
        if not validation["valid"]:
            log_fn(f"schema validation failed: {validation['errors']}")
            return {
                "status": "failed",
                "error": "invalid_data_schema",
                "errors": validation["errors"],
                "exit_code": 1,
            }

        normalized_data = validation["normalized_data"]

        # 2. 确定 chat_id(优先级:显式 chat > 反查 > 默认私聊)
        target_chat_id = chat

        if not target_chat_id and resolve_chat and source_query:
            log_fn(f"resolving chat_id: source_query={source_query!r}")
            resolved = chat_resolver.resolve_chat_id(
                source_query=source_query,
                window_minutes=window_minutes,
                debug_log_dir=debug_log_dir,
                log_fn=log_fn,
            )
            if resolved.get("status") == "resolved":
                target_chat_id = resolved["chat_id"]
                log_fn(f"resolved chat_id={target_chat_id}")
            else:
                # 反查失败,尝试默认私聊
                target_chat_id = chat_resolver.get_default_chat_id()
                if target_chat_id:
                    log_fn(f"resolve failed, using default chat_id={target_chat_id}")
                else:
                    log_fn(f"resolve failed and no default chat_id")
                    return {
                        "status": "unresolved",
                        "error": "missing_private_target",
                        "reason": resolved.get("reason", "unknown"),
                        "hint": "configure WORKBUDDY_HOME_CHANNEL_CHAT_ID in ~/.hermes/.env",
                        "exit_code": 2,
                    }

        if not target_chat_id:
            return {
                "status": "failed",
                "error": "no_chat_id",
                "reason": "neither chat nor resolve_chat provided, and no default chat_id",
                "exit_code": 3,
            }

        # 3. 发送卡片
        result = feishu_client.send_card(
            chat_id=target_chat_id,
            title=title,
            color=color,
            data=normalized_data,
            at_sender=at_sender,
            log_fn=log_fn,
        )

        if result.get("status") == "sent":
            result["exit_code"] = 0
            if quiet_success:
                # quiet_success 模式:成功时 stdout 为空(不发任何内容到 stdout)
                # MCP 工具的返回值仍然包含 status/message_id,但调用方应静默
                result["_quiet"] = True
            return result
        else:
            result["exit_code"] = result.get("exit_code", 1)
            return result
