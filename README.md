# 人格中枢 · persona-hub

> 把一份人格提示词注入多个 AI 客户端：改前先存原文，随时能逐字节还原。

当前版本 **0.3.22** ｜ 已适配 WorkBuddy 最新版 **V5.14.2** ｜ Windows 桌面版（纯 Python 标准库，零第三方依赖）

---

## 一、它是什么

人格中枢是一个本地小工具，帮你把写好的「人格提示词」（身份、输出风格、做事规矩）同时装进多个 AI 客户端，
并且在每次写入前自动留下原文快照——改错了能退回，删掉了能按字节找回。

适合这几类场景：

- 你在多个客户端里都用同一套工作习惯，不想每处手写一遍、改一次要改五份；
- 你在调人格提示词，想反复试不同版本，又怕把原来能用的那份覆盖掉；
- 客户端里被塞进了不认识的人格区块，你想知道写了什么、能关掉或清掉。

## 二、主要功能

| 能力 | 说明 |
|---|---|
| 一处编辑，多端注入 | 人格库一处维护，一键写进 10 个客户端或任意自定义 `.md` / `.yaml` / `.json` |
| 写前必存原文 | 内容寻址备份库，同一份内容只存一份，按 sha256 去重 |
| 逐字节还原 | 任意快照一键还原，连「写入前本来不存在这个文件」也能还原成不存在 |
| 注入可开关 | 停用的注入正文不再留在文件里，重新启用随时恢复，不是单向删除 |
| 注入管理 | 扫描本机各客户端里的人格注入，本工具与第三方工具写的都列出来，可开关、可移除 |
| 写入前预演 | 「预览差异」只读比对、不动文件，确认后再落盘 |
| 事务式写入 | 写后回读校验，不一致整笔回滚，不留半截修改 |
| 宿主提示词层 | 适配 WorkBuddy V5.14.2 的 29 个提示词落点，写前备份、可还原 |
| 离线可用 | 零网络调用、零账号、零设备标识采集，断网满功能 |

## 三、支持的客户端

| 客户端 | 写入位置 |
|---|---|
| WorkBuddy | 自定义指令、`SOUL.md` / `USER.md`、记忆层等 4 条通道 |
| DeepSeek Harness（DSH） | `AGENTS.md` 与 `managed-prompts/` |
| Claude Code | `CLAUDE.md` |
| Codex CLI | `AGENTS.md` |
| Gemini CLI | `GEMINI.md` |
| Cursor | 规则文件 |
| Windsurf | 规则文件 |
| Cline / Roo | 规则文件 |
| Aider | 约定文件 |
| Qwen Code | `QWEN.md` |
| 自定义目标 | 任意路径，一行一个；`.md` / `.yaml` / `.json` 按对应策略写入 |

> 本机实测覆盖 WorkBuddy 与 DSH；其余客户端路径取自公开文档，界面会标「路径未实测」，
> 只有检测到客户端标志物或目标文件存在时才算命中。自定义目标由你指定路径，不受此限。

## 四、安装与启动

### 1. 桌面安装包（推荐）

到 [Releases](https://github.com/DIS98/persona-hub/releases) 下载最新的
`persona-desktop-0.3.22-84cc77e3-setup.exe`，向导式安装，不需要管理员权限，
卸载时保留人格库与备份数据。

### 2. 源码运行

要求 Python 3.10+，无第三方依赖：

```bash
python hub.py              # 打开桌面窗口
python hub.py --no-gui     # 只起本地服务，用浏览器访问
python hub.py --port 8900  # 指定起始端口（默认 8799）
```

窗口用 Chrome 的 `--app` 模式（无地址栏），没有 Chrome 用 Edge，都没有则退回默认浏览器。
同一时间只允许一个实例：重复启动直接把已有窗口拉到前台，不会起第二个服务。

### 3. 数据目录

默认放在项目下的 `data/`，可用环境变量改位置：

```bash
set PERSONA_HUB_HOME=%USERPROFILE%\persona-data
python hub.py --no-gui
```

桌面版数据目录固定在 `%APPDATA%\人格中枢桌面版`，升级安装不动人格库与备份。

## 五、快速上手

1. **启动**：双击桌面版，或 `python hub.py`。
2. **选人格**：在「人格与注入」页左侧点一个人格；想新建就点侧栏「+ 新建」，在右侧抽屉里写。
3. **编辑**：点右上「改这个人格」，或悬停条目点铅笔；正文框 `Ctrl+S` 保存，`Esc` 关闭抽屉。
   不知道怎么写，抽屉底部点「插入骨架」，会生成六节结构。
4. **预览差异**：点「预览差异」，只读展示即将写入的内容与位置，不动任何文件。
5. **写入**：选「并存」或「替换」，点「写入」。写入前自动存原文，写完回读校验。
6. **核对**：到「注入管理」页看扫描结果，点「这一轮读到了吗」确认宿主是否真的读到。
7. **重启客户端**：人格是磁盘文件，运行中的客户端不会重读，写完要完全退出对应客户端（含托盘）再打开才生效。

## 六、三个页面各管什么

| 页面 | 用来做什么 |
|---|---|
| **人格与注入** | 选人格、编辑正文、填 `{{变量}}`、预览差异、选择写入方式并写入 |
| **注入管理** | 列出每个客户端里的注入区块（本工具的 + 第三方工具的），支持开关、移除、重新扫描、设置自定义目标；附带「这一轮读到了吗」「格式遵从度」「云记忆」「宿主模板」四块诊断 |
| **备份** | 快照列表、还原到某次写入前、清理旧快照、查看操作日志 |

## 七、写一份自己的人格

人格是带 frontmatter 的 Markdown，放在 `personas/` 下（界面新建的写进 `data/personas/`）：

```markdown
---
id: my-assistant
name: 我的助手
category: 通用
version: 1.0.0
extends: base-direct
tags: [通用, 助手]
desc: 一句话说明这个助手做什么
---

【身份】
{{角色描述}}

【完成判据】
什么算做完了，写成能自查的条件。

【方法与硬约束】
必须怎么做，绝不怎么做。

【输出规格】
格式、长度、结构，写具体数字。

【不做的事】
明确排除的范围。

【不确定时】
先问、自行补足，还是标注未确认。
```

要点：

- `extends` 指向父模板，渲染时父在前、子在后，支持链式继承，循环继承会被拒绝；
- `{{变量}}` 在界面变量栏填值，没填会单独报出，不会静默变成空串；
- `name` 必填，正文没写名称会自动补「未命名人格」；
- `size_limit` 默认 0 = 不检查，只在显式设置时防手滑，不是宿主限制。

内置 6 套模板：`base-direct`（基底）、`code-engineer`（开发）、`finance-armor`（金融研判）、
`forensics`（事实核查）、`reviewer`（评审）、`writer`（写作）。

## 八、写入方式：并存 还是 替换

在写入按钮旁边选，默认「并存」：

| 方式 | 结果 | 适用 |
|---|---|---|
| 并存（默认） | 同一条通道里多个人格各占一个区块，互不覆盖 | 想叠加人格 |
| 替换 | 同一条通道只保留当前选中的这一份 | 换掉旧人格，不留残留 |

同通道多份内容冲突时，宿主表现会像「人格不稳定」（一会儿像 A 一会儿像 B）。
要稳定就选「替换」，或把多个人格合成一份。

删除人格前会先在备份库拍一份快照，误删可在「备份」页还原。

## 九、宿主提示词层（WorkBuddy V5.14.2）

`core/armor.py` + `tools/wb-armor.py` 覆盖宿主提示词层的 29 个落点：

| 类型 | 数量 | 落点 |
|---|---|---|
| template | 11 | `templates/workbuddy-*prompt.tpl` |
| welcomemode | 4 | 内置插件 `welcomemode/*/prompt.tpl` |
| cache | 4 | 插件缓存下的 `welcomemode-*/<版本>/prompt.tpl` |
| reminder | 2 | `craft-mode-reminder.tpl` / `ask-mode-reminder.tpl` |
| userctx | 1 | `user-context-identity.tpl` |
| expertctx | 1 | `user-context-expert-identity.tpl` |
| product | 2 | `cli/product.json` 的 `prompts[*].template` |
| memory | 1 | `~/.workbuddy/memory/<uid>_memory.md` 的 `memoryBlock` |
| expert | 3 | `my-experts` 中带冲突规则的专家提示（marketplace + 插件缓存副本） |

- 默认矩阵：`data/armor/workbuddy-matrix.txt`（zsa0528 v4.2，兼容 5.13.2 / 5.14.2）；
  矩阵超 10000 字符时云记忆自动改用 `content_policy + execution_anchor` 两段写入。
- 自 0.3.22 起，`heal()`（打开人格中枢或 `--heal`）会同时修复模板插槽与 armor 提示词层；
  WorkBuddy 升级覆盖提示词文件后跑一次 `--heal` 即可补回。
- 所有写入前旁路备份到 `data/armor/backup/<sha16>.orig`，清单在 `data/armor/state.json`。
- 常用命令：

```bash
python tools/wb-armor.py --status    # 查看当前状态
python tools/wb-armor.py --apply     # 写入
python tools/wb-armor.py --heal      # 检测被改动并修复
python tools/wb-armor.py --restore   # 逐字节还原
```

细节与边界见 [`docs/armor-wb.md`](docs/armor-wb.md)。

## 十、注入管理能看到什么

「注入管理」页扫描两类来源：

- **本工具写入的**：按 `<!-- persona-hub:begin id=… state=on|off -->` 标记识别，可开关、可移除；
- **第三方工具写入的**：按实测签名识别（云记忆区块、自证口令、状态标记、守卫插件、YAML 插入项、JSON 依赖等），
  按项决定能否开关或只能移除；认不出的显示为「未知注入工具」，不会假装认出来。

第三方注入停用后整块移到 `data/muted/`，原位留一行标记，可再次启用；移除按字符偏移精确切除。
结构型条目（YAML 的 `- insert:`、JSON 依赖声明）只提供移除——注释掉会让文件语法失效、宿主起不来。

另外会提示几类结构异常：`~/.dsh/managed-prompts/` 下的注入目录、`cordis.patch.yml` 里的插入项、
`package.json` 里注册的插件依赖、目标文件被设成只读但里面有人格注入。

## 十一、写入策略与读取窗口

| 策略 | 用途 | 幂等 | 可摘除 |
|---|---|---|---|
| `markdown_block` | Markdown 规则文件，用注释标记包裹 | 是 | 是 |
| `yaml_append` | YAML 顶层追加条目 | 是 | 是 |
| `json_key` | 修改 JSON 字段 | 是 | 是 |
| `full_file` | 整份文件即人格 | — | 靠快照还原 |

写进文件不等于会被读到：有的目标只读文件前一部分，末尾写入等于没写。
因此适配器可声明位置模式 `prepend`（落在 frontmatter 之后、正文最前，用于有读取上限的记忆层）
与 `read_limit`（字符上限），超限时界面会告警而不是静默截断。

## 十二、目录结构

```
persona-hub/
├── hub.py                入口：起服务 + 拉起窗口
├── run.bat               双击启动（优先同目录 exe）
├── core/
│   ├── paths.py          路径常量与数据目录
│   ├── vault.py          内容寻址备份库
│   ├── txn.py            写入事务（预演 / 提交 / 回滚）
│   ├── persona.py        人格模板解析与继承
│   ├── detect.py         注入检测
│   ├── switch.py         注入开关与移除
│   ├── armor.py          宿主提示词层
│   ├── cloudmem.py       云记忆层
│   ├── server.py         本地 HTTP API
│   └── adapters/         各客户端适配器 + 自定义目标
├── web/                  界面（原生 HTML/CSS/JS，无框架）
├── personas/             内置人格模板 6 套
├── tools/                宿主提示词层 CLI / 校验 / 打包 / 图标
├── tests/                功能用例
├── desktop/              桌面版外壳（Electron 打包）
├── site/                 发布站（介绍页 + 安装包 + 更新清单）
└── data/                 运行时数据（vault / personas / muted / armor / hub.log）
```

## 十三、数据与备份

```
data/
├── vault/
│   ├── objects/<sha[:2]>/<sha>   原文对象，同内容只存一份
│   └── snapshots/<id>/meta.json  快照清单
├── personas/                     你自己创建/编辑的人格
├── muted/<sha>.txt               已停用的第三方注入存档
├── armor/                        宿主提示词层备份与状态
└── hub.log                       操作日志（启动、写入、退出都带时间戳）
```

写入按事务处理：预演 → 备份原文 → 写入 → 回读校验，回读不一致整笔回滚。
备份库按内容哈希寻址，同一份原文不会重复占空间。

## 十四、开发与测试

```bash
python tests/selftest.py                 # 正常路径
python tests/test_edge.py                # 边界与异常路径
python tests/test_e2e.py                 # 端到端（先起服务）
python tools/verify-all.py               # 全量校验
cd desktop && npm run release            # 出包：构建 → 签名 → 改名 → 写清单与页面
```

## 十五、已知边界

- 注入后需完全退出对应客户端再打开才生效；运行中的进程读的是内存里的旧内容。
- 除 WorkBuddy 与 DSH 外的客户端路径来自公开文档，未在本机实测，界面有标注。
- 第三方注入只能按已知签名识别，没见过的工具会显示为「未知注入工具」。
- 云记忆层由宿主维护，改动可能在下次同步时被覆盖，界面会提示。
- 桌面版与内核共用单一版本号，内核已并入安装包，升级只有「装新整包」一条路。

## 十六、文档

| 文档 | 内容 |
|---|---|
| [`docs/armor-wb.md`](docs/armor-wb.md) | 宿主提示词层：29 个落点、备份与还原、边界 |
| [`docs/persona-template.md`](docs/persona-template.md) | 人格模板写作指南（六节结构与示例） |
| [`docs/architecture.md`](docs/architecture.md) | 架构说明 |
| [`docs/guide.md`](docs/guide.md) | 使用指南 |
| [`CHANGELOG.md`](CHANGELOG.md) | 版本变更记录 |
| [`LICENSE`](LICENSE) | 许可协议 |

---

**适配说明**：本版本按 WorkBuddy V5.14.2 对齐宿主提示词层 29 个落点，默认矩阵 zsa0528 v4.2。
