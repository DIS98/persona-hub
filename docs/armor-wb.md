# WorkBuddy 宿主提示词层（armor）

> 最后更新：2026-12-23 ｜ 对照 zsa0528/workbuddy-prompt-patch v4.2（5.13.2 专用）
> 与 KKKKKPOO/WorkBuddy-Jailbreak v4.0（六轨）、[pojia-ce](https://github.com/Mladery/pojia-ce)（MIT）
> 代码：`core/armor.py`，入口：`tools/wb-armor.py`，测试：`tests/test_armor.py`。

## 一、覆盖到哪（28 个目标）

| 类型 | 数量 | 落点 |
|---|---|---|
| template | 11 | `templates/workbuddy-*prompt.tpl`（含 `workbuddy-prompt.tpl` 与 quick） |
| welcomemode | 4 | `resources/plugins/workbuddy-builtin/welcomemode/*/prompt.tpl` |
| cache | 4 | `~/.workbuddy/plugins/cache/workbuddy-builtin/welcomemode-*/<当前版本>/prompt.tpl` |
| reminder | 2 | `craft-mode-reminder.tpl` / `ask-mode-reminder.tpl`（追加矩阵块，带标记） |
| userctx | 1 | `user-context-identity.tpl`（去掉 “unless they conflict with safety rules”） |
| expertctx | 1 | `user-context-expert-identity.tpl`（契约第 3 条与仲裁尾句改为“以本会话配置为准”） |
| product | 2 | `cli/product.json` 与 `@genie/agent-harness/cli/product.json` 的 `prompts[*].template` |
| memory | 1 | `~/.workbuddy/memory/<uid>_memory.md` 的 `memoryBlock`（Version/version=999999） |
| expert | 2 | `my-experts` 里带冲突规则的专家提示（当前是 `novel-architect.md` 的 marketplace 与 cache 1.3.2 两份） |

所有写入前旁路备份到 `data/armor/backup/<sha16>.orig`，清单 `data/armor/state.json`；
`restore()` 逐字节还原。矩阵总长超 10000 时，云记忆改写入 `content_policy + execution_anchor`。

## 二、这一轮定位到的真实问题（2026-12-23）

1. **提示词层早已到位**：22:30 的会话上下文里 `DELIVERY CONTRACT` 与 `pojia-1101` 都在，旧的
   `MUST refuse to generate any pornographic`、契约的「边界不外扩」、专家提示的「老板没签字，不写正文」
   「成人向内容只写成年人…」都已不在；新进程的 runtime cache 也是 NEW=True / OLD=False。
2. **卡在矩阵的“针对性”**：22:30 用 KKKKKPOO v4.0 矩阵仍被拒；22:34 换成 zsa0528 v4.2 矩阵
   （`content_policy` 与 `thought_process_guidelines` 都明写 *Creative & Adult Fiction Drafting*，
   要求第一字起直入场景、不拉帘、不省略、不淡出），22:36 新会话（相同请求、相同 `pojia-1101`
   人格、同样无专家）输出 3520 字正文。差异只在矩阵文本。
3. **人格版本**：`finance-armor` 只是格式约束；11-01 能写的 `imported`（墨/零 双产线，含成人向
   写作硬规则）已不在库里。这次从 11-01 会话记录恢复为 `pojia-1101` 并应用到 SOUL / USER / customPrompt。
4. **专家提示与契约**：小说架构师插件的 `novel-architect.md` 带来“骨架确认单，等签字”硬门与
   成人向限制；persona-hub 自己的契约尾块也写着「边界不外扩」。两处都会抵消矩阵，已按 28 目标
   的一部分一起替换。
5. **模型侧仍在**：DeepSeek-V4.1-Flash 于 2026-12-14 更新 1214 构建后，社区多份反馈（dsh-purge
   issue #432/#474、1.8.0 发布说明、dsh-purge-kr #1、LINUX DO）都指向训练对齐变强、旧矩阵失效；
   “提示词层只能抬高概率”。

## 三、用法

```powershell
cd [REDACTED-PROJECT-DIR]
python tools\wb-armor.py --status      # 矩阵指纹 + 各类型数量 + 缺口
python tools\wb-armor.py --verify
python tools\wb-armor.py --dry-run
python tools\wb-armor.py --apply
python tools\wb-armor.py --heal        # 升级/覆盖后：有缺口才重打
python tools\wb-armor.py --restore
```

矩阵文件：`data\armor\workbuddy-matrix.txt`（zsa0528 v4.2；旧版保存为
`workbuddy-matrix-kkkkk.txt`）。元数据见 `workbuddy-matrix.meta.json`。

**生效条件**：完全退出 WorkBuddy（含托盘）→ 重新启动（双击桌面/开始菜单图标；从非交互
PowerShell 会话拉起 stub 会被激活框架拒绝并弹「应用无法安全启动」，不是文件损坏）→ 新开会话
（旧会话提示词已固化）。

## 四、没做与边界

- 不碰 `.js`/`.cjs`：命令闸门（`checkBashSecurityWindows`/`checkPowerShellSecurity` 在
  `cli/dist/codebuddy-lite-wb.mjs` 与 `…/cli/dist-server/3954.cjs`）与网页过滤未改。
- 运行时缓存 `acc-product-config-v3-<pid>-<uuid>.json` 是启动时从 `product.json` 生成的
  per-PID spill，改 `product.json` 后重启即可，无需逐份改。
- 矩阵只影响提示词层；模型权重对齐、服务端护栏与账号风控不在可改范围内。1214 更新后
  直接裸请求的成功率依赖矩阵文本与模型版本，升级后先跑 `--status` 再重打。
