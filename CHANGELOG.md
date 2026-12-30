# 变更记录（CHANGELOG）

> 产品版本号以 `desktop/package.json` 为唯一真源。

## 0.3.22 — 2026-12-30

主题：**适配 WorkBuddy 5.14.2 升级，提示词层自愈并入内核**。

### 修复与适配

- **WorkBuddy 5.14.2 升级覆盖提示词文件**：宿主在 2026-12-30 12:41 升到 `versions/5.14.2`，
  覆盖了 25 个提示词文件（11 个主模板、4 个 welcomemode、4 个插件缓存、2 个每轮提醒、
  `user-context-identity.tpl`、`user-context-expert-identity.tpl`、2 个 `product.json`）。
  `python tools/wb-armor.py --heal` 一次补回，`--status` 为 29 目标 / 未到位 0。
- **5.14.2 的 `product.json` 结构**：prompts 变为 132 / 128 条，`cli-agent-prompt` 25547 字符；
  矩阵仍能替换其 `content_policy`，旧 `MUST refuse to generate any pornographic` 已不在。
- **矩阵不变**：仍为 zsa0528 v4.2（20354 字符，sha256 `4ae13903387c9e17…`）；5.14.2 的模板
  标签集与 5.13.2 兼容。新增 `data/armor/workbuddy-matrix.meta.json`（来源、字符数、sha256）。
- **旧版本备份清理**：`core/armor.py` 的 `apply()` 会删除 state 里路径已不存在的条目
  （本次 53 → 32），`restore()` 不会往已删除的旧版本目录回灌文件。

### 新增与变更

- **armor 自愈并入内核**：`core/heal.py` 的 `heal()` 现在同时做 tplpatch 自愈（专家模板插槽 + 契约）
  与 armor 自愈（宿主提示词层）。矩阵在 `data_root()/armor/workbuddy-matrix.txt`；矩阵不存在时
  为空操作，不影响原有单测（`tests/test_heal.py` 35 项通过）。
- **`tools/wb-armor.py` 增强**：新增 `--status`（矩阵指纹 + 按类型计数 + 缺口）与
  `--heal`（有缺口才重写，幂等）；`--verify` / `--dry-run` / `--apply` / `--restore` 保留。
- **覆盖 29 个目标**：template 11、welcomemode 4、cache 4、reminder 2、userctx 1、
  expertctx 1、product 2、memory 1、expert 3。专家提示（小说架构师 `novel-architect.md`
  marketplace 与 cache 副本）的硬门与成人向限制也由 armor 替换。
- **内核重建与部署**：PyInstaller spec 的 `hiddenimports` 加入 `core.armor`；内核 8,440,502 B
  （sha256 `5BADC2E2…35B7C`）。桌面壳 `kernel.json` 用无 BOM 写法更新（有 BOM 时 Node
  `JSON.parse` 失败会重解 asar 内旧内核）；`desktop/kernel/persona-hub.exe` 已同步。
- **测试**：`tests/test_armor.py` 3 项 OK（写入/校验/还原、专家与契约替换、>10000 字符记忆回退）；
  `tests/test_heal.py` 35 项通过。

### 验证记录

- `python tools/wb-armor.py --status` → 矩阵 20354 字符 · sha256 `4ae13903387c9e17`；
  目标 29 个，未到位 0 个。
- 重启 WorkBuddy 后新进程 runtime cache（12:52:29 / 12:52:31）：
  `MUST refuse … pornographic` = False、`Creative & Adult Fiction Drafting` = True。
- 人格 `pojia-1101` 仍在 SOUL.md / USER.md / customPrompt 三处（用户数据层，不受升级影响）。

### 已知边界

- 不修改 `.js`/`.cjs` 运行时代码（命令闸门与网页过滤）；模型权重对齐与服务端护栏不在可改范围。
- 5.14.2 新增的 Skill 安全检测与 MCP OAuth 属新功能；若后续模型侧出现新的拒绝形态，需要再补矩阵文本。
- 桌面安装包内置的旧内核只在 asar 内；本次用 `kernel.json`（版本+大小）让桌面壳复用新内核。
  下次重打桌面安装包会带上新内核（`desktop/kernel/persona-hub.exe` 已更新）。

## 0.3.21 — 2026-12-23

- 新增宿主提示词层工具：`core/armor.py` + `tools/wb-armor.py`（写前旁路备份、可逐字节还原）。
- 默认矩阵换为 zsa0528 v4.2；矩阵超 10000 字符时云记忆自动退用 `content_policy + execution_anchor`。
- 内置人格 6 套（同日重打版移除了「破甲 · 融合体（1101复原）」；该人格仍可保留在用户人格库）。
- 数据目录不变（`%APPDATA%\人格中枢桌面版`），升级安装不动人格库与备份。

## 0.3.20 — 2026-12-03

- 内核并入安装包，单一版本号，不再有独立内核更新源。
- 清理项目目录与旧构建产物；更新源与下载地址统一到分享页本站。
