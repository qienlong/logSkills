"""MCP tool: resolve_workspace — resolve project repo paths.

改写自 my-skills/xh-smart/xh-log-lookup/scripts/resolve_workspace.py(219 行,只读参照)。
维护 serviceName → 项目名 → 仓库路径映射表。
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from lib import cls_api


# 默认 workspace_roots.json 路径
DEFAULT_CONFIG_PATH = "/Users/longxiaoqiang/PycharmProjects/logSkills/server/logskills_log/config/workspace_roots.json"

# 信任的仓库标记文件
REPO_MARKERS = (".git", "pom.xml", "build.gradle", "settings.gradle", "package.json")


def register(mcp, log_fn) -> None:
    """注册 resolve_workspace 工具到 FastMCP。"""

    @mcp.tool()
    def resolve_workspace(
        check: bool = False,
        update: bool = False,
    ) -> dict[str, Any]:
        """解析业务项目本地仓库路径,维护 serviceName → 项目名 → 仓库路径映射表。

        Args:
            check: 只检查映射表是否有效,不更新
            update: 扫描 XH_WORKSPACE_ROOTS 更新映射表

        Returns:
            JSON,含 workspace_roots/mappings/invalid_count/updated_at
        """
        log_fn(f"resolve_workspace called: check={check} update={update}")

        config_path = Path(DEFAULT_CONFIG_PATH)
        if not config_path.exists():
            return {
                "error": "config_not_found",
                "message": f"workspace_roots.json not found at {config_path}",
            }

        config = json.loads(config_path.read_text(encoding="utf-8"))
        workspace_roots = config.get("workspace_roots", [])
        mappings = config.get("mappings", [])

        # 从环境变量补充 workspace_roots
        env_roots = os.environ.get("XH_WORKSPACE_ROOTS", "")
        if env_roots:
            for root in env_roots.split(os.pathsep):
                root = root.strip()
                if root and root not in workspace_roots:
                    workspace_roots.append(root)

        log_fn(f"workspace_roots: {workspace_roots}")

        # 校验每个映射
        invalid_count = 0
        updated = False

        for mapping in mappings:
            project = mapping.get("project", "")
            repo_path = mapping.get("repo_path", "")

            if repo_path and _is_trusted_repo(Path(repo_path)):
                mapping["valid"] = True
            else:
                # 尝试从 workspace_roots 查找
                if update:
                    found = _find_project(project, workspace_roots)
                    if found:
                        mapping["repo_path"] = str(found)
                        mapping["valid"] = True
                        updated = True
                        log_fn(f"FIX {project} -> {found}")
                    else:
                        mapping["valid"] = False
                        invalid_count += 1
                        log_fn(f"??? {project} not found")
                else:
                    mapping["valid"] = _is_trusted_repo(Path(repo_path)) if repo_path else False
                    if not mapping["valid"]:
                        invalid_count += 1

        # 如果 update 且有变更,写回 config
        if update and updated:
            config["workspace_roots"] = workspace_roots
            config["mappings"] = mappings
            config["updated_at"] = datetime.now().isoformat()
            config_path.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
            log_fn(f"updated workspace_roots.json")

        return {
            "workspace_roots": workspace_roots,
            "mappings": mappings,
            "invalid_count": invalid_count,
            "updated_at": config.get("updated_at", ""),
        }


def _is_trusted_repo(path: Path) -> bool:
    """检查路径是否是信任的仓库(含 .git/pom.xml 等标记)。"""
    return path.is_dir() and any((path / marker).exists() for marker in REPO_MARKERS)


def _find_project(project_name: str, roots: list[str]) -> Path | None:
    """在 workspace_roots 下查找项目目录。"""
    for base in roots:
        base_path = Path(base)
        for candidate in (base_path / project_name, base_path / "workspace" / project_name):
            if _is_trusted_repo(candidate):
                return candidate
    return None
