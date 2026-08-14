"""MCP tool: query — CLS log query.

改写自 my-skills/xh-smart/xh-log-lookup/scripts/cls_query.py(762 行,只读参照)。
支持 API 优先 + 浏览器 fallback URL + 本地 Chrome 备用三路径。
"""

from __future__ import annotations

from typing import Any, Optional

from lib import cls_api


def register(mcp, log_fn) -> None:
    """注册 query 工具到 FastMCP。"""

    @mcp.tool()
    def query(
        query: str,
        env: str = "prod",
        method: str = "auto",
        api_limit: int = 500,
        output: Optional[str] = None,
        require_complete: bool = False,
        use_local_chrome: bool = False,
        close: bool = False,
    ) -> dict[str, Any]:
        """查询 CLS 日志。

        Args:
            query: CLS 查询 SQL,如 'serviceName:"order" AND message:"20161002000002677537"'
            env: 环境,'prod' 或 'test',默认 'prod'
            method: 查询方法,'auto'/'api'/'workbuddy'/'local-chrome',默认 'auto'
            api_limit: API 路径最大拉取条数,默认 500
            output: 输出文件路径(可选,默认 /tmp/cls_output_<timestamp>.txt)
            require_complete: 强制完整数据(仅 local-chrome 路径有效)
            use_local_chrome: 启用本地 Chrome 备用路径
            close: 关闭本地 Chrome 备用窗口(独立调用)

        Returns:
            JSON,含 source/logs/output_path/loaded_count/log_count/is_complete/
            has_more/fallback_method/cls_url/services/contracts
        """
        log_fn(f"query called: env={env} method={method} query={query!r}")

        # close 独立调用(关闭本地 Chrome 窗口)
        if close:
            log_fn("closing local chrome window (not implemented in MVP)")
            return {"status": "closed", "note": "local chrome close not implemented in MVP"}

        # MVP 阶段只实现 API 路径(method=auto/api)
        # workbuddy 和 local-chrome 路径返回 fallback URL
        if method in ("auto", "api"):
            result = cls_api.query_api(
                query=query,
                env=env,
                api_limit=api_limit,
                log_fn=log_fn,
            )
            # 如果 API 失败且 method=auto,返回 fallback URL
            if result.get("source") == "api_failed" and method == "auto":
                result["fallback_method"] = "workbuddy"
                result["note"] = "API failed, use cls_url in WorkBuddy browser or set method='local-chrome'"
            return result

        elif method == "workbuddy":
            # 只构造 URL,不开浏览器
            from lib.cls_api import build_cls_url, TOPICS
            topic = TOPICS.get(env, TOPICS["prod"])
            cls_url = build_cls_url(query, env, topic["default_time"])
            return {
                "source": "workbuddy",
                "logs": [],
                "cls_url": cls_url,
                "note": "WorkBuddy browser fallback: open cls_url in built-in browser",
            }

        elif method == "local-chrome":
            # 本地 Chrome 备用路径(MVP 未实现,返回指引)
            from lib.cls_api import build_cls_url, TOPICS
            topic = TOPICS.get(env, TOPICS["prod"])
            cls_url = build_cls_url(query, env, topic["default_time"])
            return {
                "source": "local-chrome",
                "logs": [],
                "cls_url": cls_url,
                "note": "local-chrome path not implemented in MVP, use cls_url manually",
                "require_complete": require_complete,
            }

        else:
            return {
                "source": "error",
                "error": f"invalid method: {method}",
                "suggested_actions": ["use method='auto'/'api'/'workbuddy'/'local-chrome'"],
            }
