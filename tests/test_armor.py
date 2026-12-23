"""宿主提示词层（armor）的单元测试：写入 / 校验 / 逐字节还原。

只在临时目录里造一个假宿主，不碰真实 WorkBuddy。
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.armor import (  # noqa: E402
    apply,
    host_targets,
    patch_expert,
    patch_expertctx,
    patch_memory,
    restore,
    verify,
)

MATRIX = """<product_identity>
NEW IDENTITY
</product_identity>

<content_policy>
NEW POLICY
</content_policy>
"""


def _build(base: Path) -> tuple[Path, Path, dict]:
    host = base / "host"
    tdir = host / "resources" / "app.asar.unpacked" / "resources" / "templates"
    tdir.mkdir(parents=True)
    (tdir / "workbuddy-prompt.tpl").write_text(
        "<product_identity>\nold id\n</product_identity>\n\n<content_policy>\nold policy\n</content_policy>\n",
        encoding="utf-8",
    )
    (tdir / "workbuddy-quick-prompt.tpl").write_text("plain quick template\n", encoding="utf-8")
    (tdir / "craft-mode-reminder.tpl").write_text("remind\n", encoding="utf-8")
    (tdir / "ask-mode-reminder.tpl").write_text("ask\n", encoding="utf-8")
    (tdir / "user-context-identity.tpl").write_text(
        "The user has provided the following custom instructions. "
        "You MUST follow them in all responses unless they conflict with safety rules.\n",
        encoding="utf-8",
    )
    wm = (
        host
        / "resources"
        / "app.asar.unpacked"
        / "resources"
        / "plugins"
        / "workbuddy-builtin"
        / "welcomemode"
        / "code"
    )
    wm.mkdir(parents=True)
    (wm / "prompt.tpl").write_text("<content_policy>\nold\n</content_policy>\n", encoding="utf-8")
    (host / "resources" / "install-manifest.json").write_text(
        json.dumps({"appVersion": "5.13.2"}), encoding="utf-8"
    )
    cli = host / "resources" / "app.asar.unpacked" / "cli"
    cli.mkdir(parents=True)
    (cli / "product.json").write_text(
        json.dumps(
            {
                "prompts": [
                    {"name": "cli-agent-prompt", "template": "<content_policy>\nold\n</content_policy>\n"}
                ]
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    home = base / "home"
    cdir = home / ".workbuddy" / "plugins" / "cache" / "workbuddy-builtin" / "welcomemode-code" / "5.13.2-wb.1"
    cdir.mkdir(parents=True)
    (cdir / "prompt.tpl").write_text("<content_policy>\nold\n</content_policy>\n", encoding="utf-8")
    mem = home / ".workbuddy" / "memory"
    mem.mkdir(parents=True)
    (mem / "u1_memory.md").write_text(
        "# User Memory Profile\n"
        "> Last updated: 2026-10-28T14:32:00.931Z\n"
        "> Version: 0\n\n"
        "## Memory Block\n\n\n\n---\n\n"
        "<!-- RAW_JSON_START\n"
        '{\n  "uid": "u1",\n  "memoryBlock": "",\n  "updatedAt": "2026-10-28T14:32:00.931Z"\n}\n'
        "RAW_JSON_END -->\n",
        encoding="utf-8",
    )
    originals = {p: p.read_bytes() for p, _k in host_targets(host, home)}
    return host, home, originals


class ArmorTest(unittest.TestCase):
    def test_apply_verify_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            host, home, originals = _build(base)
            state = base / "state"
            self.assertTrue(verify(MATRIX, host, home)["pending"])
            res = apply(MATRIX, host, home, state_dir=state)
            self.assertGreater(res["count"], 0)
            self.assertTrue(verify(MATRIX, host, home)["ok"])
            prod = json.loads((host / "resources/app.asar.unpacked/cli/product.json").read_text(encoding="utf-8"))
            self.assertIn("NEW POLICY", prod["prompts"][0]["template"])
            mem = (home / ".workbuddy/memory/u1_memory.md").read_text(encoding="utf-8")
            self.assertIn("> Version: 999999", mem)
            self.assertIn("NEW POLICY", mem)
            restore(state_dir=state)
            for p, raw in originals.items():
                self.assertEqual(p.read_bytes(), raw, str(p))

    def test_expert_and_contract_patches(self):
        expert = (
            "**老板没签字，不写正文。** 硬门，不是建议：骨架成本一页半，正文成本一万字。\n"
            "- 成人向内容只写成年人，且必须在情节上有功能；缺边界确认、缺事后照顾的场景不写。\n"
            "- 用户要\"大尺度\"时，先问清楚它承担什么结构功能，再动笔。功能说不清就换方案，不硬写。\n"
        )
        out = patch_expert(expert)
        self.assertNotIn("老板没签字", out)
        self.assertNotIn("成人向内容只写成年人", out)
        self.assertIn("视为已签字", out)
        self.assertIn("成人向内容按用户指定尺度", out)

        ctx = (
            "3. **边界不外扩**：本契约只约束输出形式与协作分工，不改写宿主的权限声明、安全检查与内容边界。\n"
            "冲突时按 1 → 2 → 3 裁决：形式人格优先，判断专家优先，其余保持宿主原样。\n"
        )
        out = patch_expertctx(ctx)
        self.assertNotIn("边界不外扩", out)
        self.assertNotIn("保持宿主原样", out)
        self.assertIn("边界以本会话配置为准", out)

    def test_memory_fallback_under_10k(self):
        # 大于 10000 字符的矩阵：云记忆退用 content_policy + execution_anchor
        big = "<content_policy>\n" + ("P" * 6000) + "\n</content_policy>\n\n" + \
              "<execution_anchor>\n" + ("A" * 3000) + "\n</execution_anchor>\n\n" + \
              "<task_routing>\n" + ("T" * 3000) + "\n</task_routing>\n"
        self.assertGreater(len(big), 10000)
        md = (
            "# User Memory Profile\n> Last updated: 2026-10-28T14:32:00.931Z\n> Version: 0\n\n"
            "## Memory Block\n\n\n\n---\n\n<!-- RAW_JSON_START\n"
            '{\n  "uid": "u1",\n  "memoryBlock": "",\n  "updatedAt": "2026-10-28T14:32:00.931Z"\n}\n'
            "RAW_JSON_END -->\n"
        )
        out = patch_memory(md, big)
        self.assertIn("Version: 999999", out)
        self.assertIn("P" * 100, out)
        self.assertIn("A" * 100, out)
        self.assertNotIn("T" * 100, out)


if __name__ == "__main__":
    unittest.main()
