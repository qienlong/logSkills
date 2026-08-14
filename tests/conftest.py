"""pytest fixtures for logSkills tests.

复用 hermes_venv 的 python3,不在 logSkills 单独建 venv(宪法原则 IV)。
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

import pytest


# ============================================================================
# 路径 fixtures
# ============================================================================

@pytest.fixture
def project_root() -> Path:
    """logSkills 仓库根目录。"""
    return Path(__file__).resolve().parent.parent


@pytest.fixture
def server_dir(project_root: Path) -> Path:
    """MCP Server 目录:server/logskills_log/。"""
    return project_root / "server" / "logskills_log"


@pytest.fixture
def skills_dir(project_root: Path) -> Path:
    """skills 目录。"""
    return project_root / "skills"


@pytest.fixture
def modules_dir(skills_dir: Path) -> Path:
    """xh-log-lookup 的 modules 目录。"""
    return skills_dir / "xh-log-lookup" / "references" / "modules"


@pytest.fixture
def workspace_roots_path(server_dir: Path) -> Path:
    """workspace_roots.json 路径。"""
    return server_dir / "config" / "workspace_roots.json"


@pytest.fixture
def hermes_venv_python() -> str:
    """hermes_venv python3 路径。"""
    return "/Users/longxiaoqiang/PycharmProjects/horae/hermes_venv/bin/python3"


# ============================================================================
# 临时目录 fixtures(测试用,自动清理)
# ============================================================================

@pytest.fixture
def tmp_cls_output(tmp_path: Path) -> Path:
    """临时 CLS 输出文件路径。"""
    return tmp_path / "cls_output.txt"


@pytest.fixture
def tmp_debug_log_dir(tmp_path: Path) -> Path:
    """临时飞书卡片调试日志目录。"""
    d = tmp_path / "xh-log-lookup-route"
    d.mkdir(parents=True, exist_ok=True)
    return d


# ============================================================================
# Mock 数据 fixtures(placeholder,implement 阶段 T029 填充真实数据)
# ============================================================================

@pytest.fixture
def sample_order_id() -> str:
    """样本 orderId(placeholder,T029 替换为真实业务标识符)。"""
    return "20161002000002677537"


@pytest.fixture
def sample_trace_id() -> str:
    """样本 traceId(placeholder)。"""
    return "110e6550d81fb1bc"


@pytest.fixture
def sample_feishu_card_data() -> dict:
    """符合 feishu_card_schema 的样本卡片数据。"""
    return {
        "summary_fields": [
            {"label": "orderId", "value": "20161002000002677537"},
            {"label": "traceId", "value": "110e6550d81fb1bc"},
            {"label": "结果", "value": "下单成功"},
        ],
        "call_chain": [
            {
                "level": "INFO",
                "time": "2026-07-20 15:30:50.784",
                "service": "order",
                "content": "发起下单请求 orderId=20161002000002677537",
            },
            {
                "level": "ERROR",
                "time": "2026-07-20 15:30:50.813",
                "service": "order",
                "content": "NullPointerException at LoanController.java:123",
            },
        ],
        "log_count": 2,
        "table_data": [
            {
                "headers": ["时间", "服务", "级别", "内容"],
                "rows": [
                    ["15:30:50.784", "order", "INFO", "发起下单请求"],
                    ["15:30:50.813", "order", "ERROR", "NullPointerException"],
                ],
            }
        ],
        "analysis": "根因:LoanController.java:123 空指针,orderId=20161002000002677537 下单失败。",
    }


@pytest.fixture
def sample_cls_api_response() -> dict:
    """CLS API 样本响应(placeholder)。"""
    return {
        "source": "api",
        "logs": [
            {
                "timestamp": "2026-07-20 15:30:50.784",
                "serviceName": "order",
                "level": "INFO",
                "message": "发起下单请求 orderId=20161002000002677537",
                "traceId": "110e6550d81fb1bc",
            }
        ],
        "output_path": "/tmp/cls_output_test.txt",
        "loaded_count": 1,
        "log_count": 1,
        "is_complete": True,
        "has_more": False,
        "fallback_method": None,
        "cls_url": "https://datasight-1300455117.internal.clsconsole.tencent-cloud.com/cls/search?topic_id=f6748b3a-8ab8-4191-b848-cb90b1598901",
    }


@pytest.fixture
def env_credentials(monkeypatch) -> dict:
    """Mock 飞书/CLS 凭证(从 ~/.hermes/.env 读取,测试时用 monkeypatch)。"""
    creds = {
        "FEISHU_APP_ID": "test_app_id",
        "FEISHU_APP_SECRET": "test_app_secret",
        "FEISHU_BOT_USER_ID": "test_bot_user_id",
        "WORKBUDDY_HOME_CHANNEL_CHAT_ID": "test_chat_id",
        "CLS_TOPIC_ID_PROD": "f6748b3a-8ab8-4191-b848-cb90b1598901",
        "CLS_TOPIC_ID_TEST": "1f92a7ca-cf46-4f4f-92dd-72c5df5910dc",
        "XH_WORKSPACE_ROOTS": "/Users/longxiaoqiang/IdeaProjects",
    }
    for k, v in creds.items():
        monkeypatch.setenv(k, v)
    return creds
