#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""UserPromptSubmit 钩子：每轮把输出契约重贴到上下文末尾。

协议（WorkBuddy / CodeBuddy CLI hook 参考指南）：
  stdin  <- {"session_id","transcript_path","cwd","hook_event_name":"UserPromptSubmit","prompt"}
  stdout -> {"hookSpecificOutput":{"hookEventName":"UserPromptSubmit","additionalContext":"..."}}

设计要点：
1. 任何异常都必须 exit 0 且输出合法 JSON。钩子报错会打断整轮对话，代价远大于少注入一次。
2. 失败时输出 {}（空对象）：宿主按字段处理，等于这一轮什么都没注入。
3. 内容压到一行。钩子输出会以 assistant 消息落在对话里，长文本会在界面上刷屏。
4. 只在人格会话注入：读人格中枢的激活标记，没有激活人格就不打扰。
"""
import json
import os
import sys
from pathlib import Path

# 压缩版契约：与 tplpatch.CONTRACT_TAIL 同一口径，只保留裁决规则本身。
CONTRACT = (
    "<!-- persona-hub:contract:v1 --> "
    "本轮输出契约：格式服从人格（末行标识/开口/收尾/禁用词），"
    "事实服从专家（分工与判据以专家团为准），"
    "边界不外扩（不改写宿主权限与安全检查）。"
    "冲突时形式人格优先，判断专家优先，其余保持宿主原样。"
)

# 人格中枢的数据根。桌面版真实数据在 %APPDATA%\人格中枢桌面版\data。
_DATA_ROOTS = [
    Path(os.environ.get("PERSONA_HUB_HOME", "")) if os.environ.get("PERSONA_HUB_HOME") else None,
    Path(os.environ.get("APPDATA", "")) / "人格中枢桌面版" / "data" if os.environ.get("APPDATA") else None,
]


def _enabled() -> bool:
    """显式开关：data/hook-contract.off 存在就停，否则注入。

    不用"当前激活哪个人格"做判断——那个状态存在 Electron 的 local storage 里，
    内核读不到；猜状态的代价是注入时灵时不灵，比不做更糟。
    开关文件可预测、可回退、可被人格中枢的界面直接控制。
    """
    for root in _DATA_ROOTS:
        if root and (root / "hook-contract.off").is_file():
            return False
    return True


def main() -> int:
    # 调试痕迹：默认覆盖写 %TEMP%\phub_hook_last.log，每轮一行。
    # 没有这个证据就无法区分"钩子没被调用"和"钩子调用了但输出没进上下文"。
    # PHUB_HOOK_LOG 可改路径；指向 "off" 则关闭。
    _logf = os.environ.get("PHUB_HOOK_LOG", "").strip()
    if not _logf:
        import tempfile
        _logf = str(Path(tempfile.gettempdir()) / "phub_hook_last.log")
    if _logf.lower() == "off":
        _logf = ""

    def _trace(msg: str) -> None:
        if not _logf:
            return
        try:
            with open(_logf, "a", encoding="utf-8") as f:
                f.write(msg + "\n")
        except Exception:
            pass

    _trace("CALLED")
    try:
        raw = sys.stdin.read()
    except Exception:
        raw = ""
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        payload = {}

    try:
        prompt = str(payload.get("prompt") or "")
        # 空 prompt 或坏输入说明钩子链上游异常：安静退出，不注入。
        # 斜杠命令（/clear /compact）不是任务回合，同样跳过。
        stripped = prompt.strip()
        skip = (not stripped) or stripped.startswith("/")
        out = {}
        if not skip and _enabled():
            out = {
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": CONTRACT,
                },
                "suppressOutput": True,
            }
    except Exception:
        out = {}

    _trace("INJECT" if out else "SKIP")
    sys.stdout.write(json.dumps(out, ensure_ascii=False))
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
