#!/usr/bin/env python3
"""Tests for current xh-log-lookup module references."""

from __future__ import annotations

from pathlib import Path

import pytest


SKILL_ROOT = Path(__file__).resolve().parents[2] / "skills" / "xh-log-lookup"
MODULES_DIR = SKILL_ROOT / "references" / "modules"
SKILL_FILE = SKILL_ROOT / "SKILL.md"

EXPECTED_MODULES = {
    "light-asset.md": ("light-asset", "h5-loan", "guide-order"),
    "customer-order.md": ("customer-order", "order", "cif"),
    "promotion-channel.md": ("promotion-channel", "boss-mgr-api", "channel"),
    "traffic-flow.md": ("traffic-flow", "thor-app-gateway", "zeusapi"),
    "janus.md": ("janus", "janus-web-mgt", "janus-web-openapi"),
    "ops.md": ("ops", "ops-webadmin", "ops-rest"),
}

SPECIAL_REFERENCES = {
    "thor-channelprice-code-trace.md": (
        "channelPrice",
        "调用链路总览",
        "PartnerLoanServiceImpl",
        "thor-app-gateway",
    ),
}


def table_rows(text: str) -> list[str]:
    """Return markdown table data rows, excluding header/separator rows."""
    return [
        line
        for line in text.splitlines()
        if line.strip().startswith("|")
        and "场景" not in line
        and "项目名" not in line
        and "步骤" not in line
        and not all(c in "|-: " for c in line)
    ]


def test_skill_references_current_modules_only():
    text = SKILL_FILE.read_text(encoding="utf-8")

    for module_name in EXPECTED_MODULES | SPECIAL_REFERENCES:
        assert f"references/modules/{module_name}" in text

    stale_modules = (
        "loan-core.md",
        "channel-access.md",
        "traffic-product.md",
        "order-account.md",
        "ops-backend.md",
        "gateway-guide.md",
    )
    for module_name in stale_modules:
        assert f"references/modules/{module_name}" not in text


def test_modules_directory_contains_current_modules_only():
    actual_modules = {path.name for path in MODULES_DIR.glob("*.md")}
    assert actual_modules == set(EXPECTED_MODULES) | set(SPECIAL_REFERENCES)


@pytest.mark.parametrize("module_name, keywords", EXPECTED_MODULES.items())
def test_current_module_has_required_structure(module_name: str, keywords: tuple[str, ...]):
    text = (MODULES_DIR / module_name).read_text(encoding="utf-8")

    assert "## 覆盖项目" in text
    for keyword in keywords:
        assert keyword in text, f"{module_name} missing keyword: {keyword}"

    rows = table_rows(text)
    assert len(rows) >= 5, f"{module_name} has only {len(rows)} table rows, need >= 5"


@pytest.mark.parametrize("module_name, keywords", SPECIAL_REFERENCES.items())
def test_special_reference_has_expected_content(module_name: str, keywords: tuple[str, ...]):
    text = (MODULES_DIR / module_name).read_text(encoding="utf-8")

    for keyword in keywords:
        assert keyword in text, f"{module_name} missing keyword: {keyword}"
