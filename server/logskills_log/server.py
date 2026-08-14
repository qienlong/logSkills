#!/usr/bin/env python3
"""logskills_log MCP Server

单一 MCP Server,聚合日志查询、飞书卡片发送、锚点校验、工作区解析、SSO 会话等工具。
通过 stdio 协议被 Hermes 以子进程方式启动,复用 horae/hermes_venv。

用法:
  python3 server.py                # stdio 模式(供 Hermes 子进程调用)
  python3 server.py --help         # 查看帮助
"""

import argparse
import os
import sys
from datetime import datetime

# 将项目根目录加入 Python 路径,让 `from lib.xxx import ...` 能工作
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(os.path.dirname(_script_dir))  # server/logskills_log/ → logSkills/

if _project_root not in sys.path:
    sys.path.insert(0, _script_root := _script_dir)  # 让 `from lib.xxx` 和 `from tools.xxx` 可用

# 加载 .env(优先 ~/.hermes/.env,回退到项目根目录)
from dotenv import load_dotenv

_env_path = os.path.expanduser("~/.hermes/.env")
if os.path.exists(_env_path):
    load_dotenv(_env_path)
else:
    load_dotenv()  # 回退到系统环境变量

from mcp.server.fastmcp import FastMCP

# 业务日志打印到 stderr(stdout 被 MCP 协议占用)
_BUSINESS_LOG = True


def _log(msg: str) -> None:
    """打印业务日志到 stderr,用于调试跟踪。"""
    if _BUSINESS_LOG:
        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] [logskills-log] {msg}",
            file=sys.stderr,
            flush=True,
        )


# 创建 MCP Server
mcp = FastMCP("logskills_log")


# ============================================================================
# 工具注册
# ============================================================================
# 工具实现从 tools/ 目录导入,在此注册到 FastMCP。
# 每个工具模块导出一个 register(mcp) 函数,内部用 @mcp.tool() 装饰器注册。

from tools import cls_query  # noqa: E402
from tools import send_feishu_card  # noqa: E402
from tools import validate_card_schema  # noqa: E402
from tools import validate_query_anchors  # noqa: E402
from tools import resolve_workspace  # noqa: E402
from tools import argus_session  # noqa: E402

# 注册 US1 的 5 个工具
cls_query.register(mcp, _log)
send_feishu_card.register(mcp, _log)
validate_card_schema.register(mcp, _log)
validate_query_anchors.register(mcp, _log)
resolve_workspace.register(mcp, _log)

# 注册 US2 的 1 个工具
argus_session.register(mcp, _log)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--log-level",
        default="info",
        choices=["none", "error", "warn", "info", "debug"],
        help="日志级别(默认 info)",
    )
    args = parser.parse_args()

    if args.log_level == "none":
        global _BUSINESS_LOG
        _BUSINESS_LOG = False

    _log(f"logskills_log MCP Server starting (log_level={args.log_level})")
    _log(f"project_root={_project_root}")
    _log(f"registered tools: query, send_feishu_card, validate_card_schema, "
         f"validate_query_anchors, resolve_workspace, argus_session")

    # stdio 模式启动
    mcp.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
