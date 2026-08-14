#!/usr/bin/env python3
"""Scan Java controllers and @Service RPC entries for module reference population.

Usage:
    python3 scripts/scan_controllers.py [--project PROJECT_NAME] [--module MODULE_NAME]
                                        [--format json|markdown] [--output FILE]

扫描 17 个业务项目的 controller 层 + @Service RPC 入口,输出:
- serviceName / 方法入口(ClassName#method) / 日志锚点候选 / 请求路径(HTTP)

用于 T026 填充 references/modules/*.md 的流程追踪入口表。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# 项目 → module 映射(与 workspace_roots.json 对齐)
PROJECT_TO_MODULE = {
    "H5LoanProject": "light-asset",
    "zeus": "traffic-flow",
    "weixin_h5api": "light-asset",
    "channel": "promotion-channel",
    "thor": "traffic-flow",
    "zeus-platform-service-impl": "traffic-flow",
    "order": "customer-order",
    "guide-order": "light-asset",
    "guide-account": "light-asset",
    "cif": "customer-order",
    "bossmgr": "promotion-channel",
    "lanaya-api": "light-asset",
    "lanayafront": "light-asset",
    "lanaya": "light-asset",
    "lanayamgr": "light-asset",
    "janus": "janus",
    "ops5.0-server": "ops",
}

# 项目 → serviceName 映射(注意: thor 项目对应 3 个 serviceName,此处取主 serviceName)
PROJECT_TO_SERVICE = {
    "H5LoanProject": "h5-loan",
    "zeus": "zeusapi",
    "weixin_h5api": "weixin-h5api",
    "channel": "channel",
    "thor": "thor-app-gateway",
    "zeus-platform-service-impl": "zeus-platform-service",
    "order": "order",
    "guide-order": "guide-order",
    "guide-account": "guide-account",
    "cif": "cif",
    "bossmgr": "boss-mgr-api",
    "lanaya-api": "lanaya-api",
    "lanayafront": "lanaya-front",
    "lanaya": "lanaya",
    "lanayamgr": "lanaya-mgr-api",
    "janus": "janus-web-mgt",
    "ops5.0-server": "ops-webadmin",
}

# RPC 服务(无 HTTP controller,research R-002)
RPC_PROJECTS = {"channel", "cif", "lanaya", "lanayamgr"}

IDEA_ROOT = Path("/Users/longxiaoqiang/IdeaProjects")

# Java 注解正则
RE_CONTROLLER = re.compile(r"@(Rest)?Controller\b")
RE_SERVICE = re.compile(r"@Service\b")
RE_REQUEST_MAPPING = re.compile(r'@RequestMapping\s*(?:\(\s*(?:"([^"]*)"|value\s*=\s*"([^"]*)")\s*\))?')
RE_GET_MAPPING = re.compile(r'@GetMapping\s*(?:\(\s*(?:"([^"]*)"|value\s*=\s*"([^"]*)")\s*\))?')
RE_POST_MAPPING = re.compile(r'@PostMapping\s*(?:\(\s*(?:"([^"]*)"|value\s*=\s*"([^"]*)")\s*\))?')
RE_CLASS_DECL = re.compile(r"public\s+(?:abstract\s+)?class\s+(\w+)")
RE_METHOD_DECL = re.compile(
    r"(?:public|protected)\s+(?:static\s+)?(?:\w+(?:<[^>]*>)?)\s+(\w+)\s*\([^)]*\)\s*(?:throws[^{]*)?\{"
)
RE_LOG_STMT = re.compile(r'(?:log|logger|LOG|LOGGER)\.(?:info|warn|error|debug)\s*\(\s*"([^"]*)"')


def scan_project(project_name: str) -> dict[str, Any]:
    """扫描单个项目,返回 controller/service 入口清单。"""
    project_path = IDEA_ROOT / project_name
    if not project_path.exists():
        return {"project": project_name, "error": f"path not found: {project_path}", "entries": []}

    service_name = PROJECT_TO_SERVICE.get(project_name, project_name)
    is_rpc = project_name in RPC_PROJECTS
    module = PROJECT_TO_MODULE.get(project_name, "unknown")

    entries: list[dict[str, Any]] = []

    # 判断项目是否有 controller 目录(用户规则: 有 controller 目录用 controller 入口,
    # 无 controller 目录用 @Service Dubbo 接口)
    controller_dirs = [
        d for d in project_path.rglob("controller")
        if d.is_dir() and "/test/" not in str(d) and "/target/" not in str(d)
    ]
    has_controller_dir = len(controller_dirs) > 0

    if has_controller_dir:
        # 有 controller 目录: 只扫描 controller 目录下的 Java 文件
        java_files = []
        for d in controller_dirs:
            java_files.extend(sorted(d.glob("*.java")))
        entry_mode = "controller"
    else:
        # 无 controller 目录: 扫描所有 Java 文件找 @Service Dubbo 接口
        java_files = sorted(project_path.rglob("*.java"))
        entry_mode = "service"

    for java_file in java_files:
        # 跳过 test/target 目录
        if "/test/" in str(java_file) or "/target/" in str(java_file):
            continue
        try:
            content = java_file.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue

        if entry_mode == "controller":
            # controller 模式: 只收 @Controller/@RestController
            if not RE_CONTROLLER.search(content):
                continue
            is_controller = True
            is_service_entry = False
        else:
            # service 模式: 只收 @Service(Dubbo 接口)
            if not RE_SERVICE.search(content):
                continue
            is_controller = False
            is_service_entry = True

        # 提取类名
        class_match = RE_CLASS_DECL.search(content)
        if not class_match:
            continue
        class_name = class_match.group(1)

        # 提取类级别 request mapping(仅 controller 模式)
        class_mapping = ""
        if entry_mode == "controller":
            rm_match = RE_REQUEST_MAPPING.search(content[: class_match.start()] + content[class_match.end():][:200])
            if rm_match:
                class_mapping = rm_match.group(1) or rm_match.group(2) or ""

        # 提取方法
        methods = _extract_methods(content, class_name, is_controller, is_service_entry)
        entries.extend(methods)

    return {
        "project": project_name,
        "service_name": service_name,
        "module": module,
        "is_rpc": is_rpc,
        "entry_mode": entry_mode,
        "has_controller_dir": has_controller_dir,
        "java_file_count": len(java_files),
        "entry_count": len(entries),
        "entries": entries,
    }


def _extract_methods(content: str, class_name: str, is_controller: bool, is_service_entry: bool) -> list[dict[str, Any]]:
    """从类内容中提取方法入口。"""
    methods: list[dict[str, Any]] = []

    # 找所有方法声明
    for match in RE_METHOD_DECL.finditer(content):
        method_name = match.group(1)
        # 跳过 getter/setter/toString 等
        if method_name in ("toString", "hashCode", "equals", "getClass"):
            continue
        if method_name.startswith(("get", "set", "is")) and len(method_name) <= 10:
            continue

        # 方法体范围(从 { 到匹配的 })
        body_start = match.end() - 1
        body = _extract_method_body(content, body_start)

        # 找日志锚点(方法体内第一个 log.xxx("...") 的字符串)
        log_anchor = ""
        log_match = RE_LOG_STMT.search(body)
        if log_match:
            log_anchor = log_match.group(1)[:80]  # 截断到 80 字符

        # 找请求路径
        # 在方法声明前 200 字符找 @GetMapping/@PostMapping
        before_method = content[max(0, match.start() - 200): match.start()]
        path = ""
        gm = RE_GET_MAPPING.search(before_method) or RE_POST_MAPPING.search(before_method)
        if gm:
            path = gm.group(1) or gm.group(2) or ""

        # 方法入口格式
        if is_controller:
            entry = f"{class_name}#{method_name}"
            entry_type = "HTTP"
        elif is_service_entry:
            entry = f"@Service {class_name}#{method_name}"
            entry_type = "RPC"
        else:
            entry = f"{class_name}#{method_name}"
            entry_type = "INTERNAL"

        methods.append({
            "class_name": class_name,
            "method_name": method_name,
            "method_entry": entry,
            "entry_type": entry_type,
            "log_anchor": log_anchor,
            "http_path": path,
            "scene_hint": _guess_scene(method_name, log_anchor),
        })

    return methods


def _extract_method_body(content: str, brace_start: int) -> str:
    """提取从 { 开始到匹配 } 的方法体。"""
    depth = 0
    i = brace_start
    while i < len(content):
        if content[i] == "{":
            depth += 1
        elif content[i] == "}":
            depth -= 1
            if depth == 0:
                return content[brace_start:i + 1]
        i += 1
    return content[brace_start:]


def _guess_scene(method_name: str, log_anchor: str) -> str:
    """根据方法名和日志锚点猜测场景名。"""
    if log_anchor:
        return log_anchor[:30]
    # 从方法名猜测
    name_hints = {
        "create": "创建",
        "add": "新增",
        "save": "保存",
        "update": "更新",
        "delete": "删除",
        "remove": "删除",
        "query": "查询",
        "get": "获取",
        "list": "列表",
        "page": "分页",
        "detail": "详情",
        "load": "加载",
        "submit": "提交",
        "apply": "申请",
        "pay": "支付",
        "sign": "签约",
        "verify": "校验",
        "check": "检查",
        "process": "处理",
        "handle": "处理",
        "callback": "回调",
        "notify": "通知",
    }
    name_lower = method_name.lower()
    for keyword, hint in name_hints.items():
        if keyword in name_lower:
            return f"{hint}{method_name}"
    return method_name


def scan_all(project_filter: str | None = None, module_filter: str | None = None) -> list[dict[str, Any]]:
    """扫描所有或指定项目。"""
    results = []
    for project in sorted(PROJECT_TO_MODULE.keys()):
        if project_filter and project != project_filter:
            continue
        if module_filter and PROJECT_TO_MODULE[project] != module_filter:
            continue
        result = scan_project(project)
        results.append(result)
    return results


def to_markdown(results: list[dict[str, Any]]) -> str:
    """转换为 markdown 表格(每 module 一张表)。"""
    lines = []
    # 按 module 分组
    modules: dict[str, list[dict[str, Any]]] = {}
    for r in results:
        modules.setdefault(r["module"], []).append(r)

    for module_name in sorted(modules.keys()):
        lines.append(f"## Module: {module_name}")
        lines.append("")
        lines.append("| serviceName | project | 方法入口 | 类型 | 日志锚点 | HTTP路径 | 场景 |")
        lines.append("|------------|---------|---------|------|---------|---------|------|")
        for r in modules[module_name]:
            for e in r["entries"]:
                lines.append(
                    f"| {r['service_name']} | {r['project']} | {e['method_entry']} | {e['entry_type']} | {e['log_anchor']} | {e['http_path']} | {e['scene_hint']} |"
                )
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Scan Java controllers and @Service RPC entries")
    parser.add_argument("--project", help="只扫描指定项目")
    parser.add_argument("--module", help="只扫描指定 module(light-asset/traffic-flow/customer-order/promotion-channel/janus/ops)")
    parser.add_argument("--format", choices=["json", "markdown"], default="json", help="输出格式")
    parser.add_argument("--output", help="输出文件路径(默认 stdout)")
    parser.add_argument("--max-entries", type=int, default=0, help="每项目最多输出条数(0=不限)")
    args = parser.parse_args()

    results = scan_all(project_filter=args.project, module_filter=args.module)

    # 截断
    if args.max_entries > 0:
        for r in results:
            r["entries"] = r["entries"][:args.max_entries]

    # 输出
    if args.format == "markdown":
        output = to_markdown(results)
    else:
        output = json.dumps(results, indent=2, ensure_ascii=False)

    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"written to {args.output}", file=sys.stderr)
    else:
        print(output)

    # 汇总
    total_entries = sum(r["entry_count"] for r in results)
    print(f"\n# Summary: {len(results)} projects, {total_entries} entries", file=sys.stderr)


if __name__ == "__main__":
    main()
