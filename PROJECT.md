# PROJECT.md — 人格中枢（persona-hub）

> 新会话读这一页就能开工，不用回头问。完整交接见 `docs/过程报告.md`（只有一份，永远最新）。
> 最后更新 2026-12-30 13:00 ｜ 产品版本 **0.3.22**（单一版本号，内核已并入安装包）｜ 已签名出包并通过本地自检（`check_release --local` 5/5、打包契约 0 失败 / 3 警告）｜ 本版包 `persona-desktop-0.3.22-84cc77e3-setup.exe`（114,938,080 B，sha256 `84cc77e3…`）｜ **分享页 0.3.22 待交付码头部署，线上仍为 0.3.21** ｜ 本机已装实例仍是 0.3.21（runtime 内核已是含 armor 自愈的 12-30 构建）

## 现场参数（下次判断残留、回滚、卸载都靠这几个值）

| 项 | 值 |
|---|---|
| 开发源目录 | `[REDACTED-PROJECT-DIR]`（改这里，产物从这里出） |
| 已安装目录 | **本机现装 `[REDACTED-INSTALL-DIR]`，0.3.20（2026-12-03 00:23 装，用户已确认可用）**。默认安装位是 `%LOCALAPPDATA%\Programs\persona-desktop`（perUser 安装，不再需要管理员）。新架构下 `resources\` 只有 `app.asar`，**没有 `backend\` 子目录**；内核启动时从 asar 解到 `%APPDATA%\人格中枢桌面版\runtime\persona-hub.exe` 复用，`kernel.json` 记版本与大小 |
| 用户数据目录 | `%APPDATA%\人格中枢桌面版\`（`data\personas`、`data\vault`、`data\hub.log`、`shell.log`、`ui-flags.json`、`runtime\`＝内核运行副本） |
| 卸载器 | `[REDACTED-INSTALL-DIR] 人格中枢桌面版.exe`；卸载项在 **HKLM**（全机安装） |
| 进程名 | `人格中枢桌面版.exe`（唯一入口）· `persona-hub.exe`（内核子进程，从 `%APPDATA%\…\runtime\` 运行，安装目录里没有这个文件） |
| 宿主安装形态 | WorkBuddy **5.12+ 是多版本目录**：`<安装根>\versions\<版本>\resources\`，模板在 `resources\app.asar.unpacked\resources\templates`。5.11 及以前 `resources\` 直接挂在安装根下。本机安装根 `[REDACTED-HOST-INSTALL]`（由注册表 `HKLM\...\Uninstall` 的 `DisplayIcon` 自动识得，不再靠写死盘符） |
| 更新源（真源） | **分享页本站，只有一条通道**：`https://persona-hub.example.invalid/desktop-version.json?sharecode=[REDACTED-SHARECODE]`。**必须带码，匿名 403**。同目录的 `version.json` 是内核旧清单，`retired: true`，仅存档（内核不再单独升级）。部署真源目录 `[REDACTED-PROJECT-DIR]\site\`（部署目标是 python 沙盒，startCmd 依赖 `site\serve_range.py`，由 `_tools\sync-serve.py` 分发）。**站点只留最新一版**，旧包备份在 `_backup/persona-hub/` |
| 回滚包归档 | `[REDACTED-BACKUP-DIR]\persona-hub\cloud-prune-20261105\`（0.3.13 exe + 1.14.11 zip，哈希 `b59a40c3…` / `e0970764…`）；`[REDACTED-BACKUP-DIR]\2026-11-04-prune-cloud\`（2.6.12 exe + 2.0.2/2.0.3/2.0.4 apk，本轮补档见 `SHA256SUMS-20261105`）；上一版桌面包另存 `desktop\release\人格中枢桌面版-Setup-0.3.13.exe`。回滚 = 放回 payload 重构建重部署。各站站点目录只留最新版，本地旧包已删 |
| 下载页 | `[REDACTED-PROJECT-DIR]\site\index.html` → `https://persona-hub.example.invalid/?sharecode=[REDACTED-SHARECODE]`（页面、包、清单同一台，同源） |
| 构建命令 | **`cd desktop && npm run release`**（= fetch-kernel → electron-builder nsis → 自签 → 按 sha8 改名 → 写 `site/desktop-version.json` 与页面）。构建前先在内核项目重打 `.build\venv\Scripts\pyinstaller --noconfirm --workpath pyi-work --distpath dist persona-hub.spec`（在 `.build\` 里跑） |
| 全量门禁 | `python tools/verify-all.py`（六组，约 4 分钟；项数以输出为准）。Windows 控制台建议 `PYTHONUTF8=1`，否则子用例输出按 GBK 解码会报"无汇总行" |
| 单一真源 | **只有一份版本号**：`desktop/package.json` 的 `version`。内核启动时由外壳注入 `PERSONA_APP_VERSION`，不再有自己的发布版本 |

## 本轮改动（2026-12-30）：升 0.3.22 — 适配 WorkBuddy 5.14.2，armor 自愈进内核

**起因**：WorkBuddy 12-30 12:41 升到 5.14.2，覆盖了 25 个提示词文件；修复后按用户要求升版并写更新文档。

### 改了什么

| 文件 | 改动 |
|---|---|
| `core/heal.py` | `heal()` 同时做 tplpatch 自愈 + armor 自愈；新增 `armor_matrix_path()`、`_heal_armor()`。矩阵在 `data_root()/armor/workbuddy-matrix.txt`，矩阵不存在时空操作 |
| `core/armor.py` | `apply()` 清理 state 里路径已不存在的旧版本条目（本次 53 → 32）；`MATRIX_TAGS` 加入 `task_routing`、记忆回退、专家/契约补丁沿用 |
| `tools/wb-armor.py` | 新增 `--status`（矩阵指纹 + 分类计数）、`--heal`（有缺口才重写，幂等）；默认矩阵 zsa0528 v4.2 |
| `core/paths.py` | 回落版本 0.3.21 → 0.3.22 |
| `desktop/package.json` | 0.3.21 → 0.3.22 |
| `desktop/release-notes.json` | 0.3.22 更新说明（6 条） |
| `.build/persona-hub.spec` | `hiddenimports` 加入 `core.armor` |
| `CHANGELOG.md` | 新建（README 一直链着它）：记录 0.3.22 / 0.3.21 / 0.3.20 |
| `README.md`、`docs/armor-wb.md` | 版本号、WorkBuddy 5.14.2、29 个落点、heal 说明 |
| `desktop/kernel/persona-hub.exe` | 同步 0.3.22 内核 |

### 产物与验证

| 项 | 值 |
|---|---|
| 内核 | `.build/dist/persona-hub.exe` 8,440,292 B，sha256 `282B151D00B6E7D923057703038F366AA8B38D6D162372D51B71E795E0FFCD7D` |
| 安装包 | `persona-desktop-0.3.22-84cc77e3-setup.exe`，114,938,080 B，sha256 `84cc77e356a739d0c0e15bbc6ceb78d36beedaaeb9c70dc350cd564ead3b5d85`；自签（AuthStatus UnknownError 既定）；`site\` 与 `desktop\release\` 各一份 |
| 测试 | `tests/test_armor.py` 3 项 OK；`tests/test_heal.py` 35 项通过；`wb-armor --status` 29 目标 / 未到位 0 |
| 本地发布校验 | `python tools/check_release.py --local`：5 项通过 0 失败；`check_package_contract.py site`：0 失败 / 3 警告（旧 zip、serve 脚本、旧 exe 兜底提示） |
| 回滚位 | `[REDACTED-BACKUP-DIR]\persona-hub\20261230_pre-0.3.22\`（0.3.21 安装包、旧清单/页面、旧 kernel 备份） |

### 宿主侧修复（同一天早些时候）

- WorkBuddy 5.14.2 覆盖 25 个提示词文件；`wb-armor --heal` 补回，`--status` 恢复 29 目标 / 未到位 0；重启后新进程 runtime cache 为 OLD=False / CREATIVE=True；人格 `pojia-1101` 仍在 SOUL/USER/customPrompt。
- 桌面版运行时已先用含 armor 自愈的 12-30 内核替换；`kernel.json` 用无 BOM 写法重写（有 BOM 时 Node `JSON.parse` 失败会重解 asar 内旧内核）。

**未做**：分享页上传/部署（交付码头）；没有在本机运行 0.3.22 安装器（会覆盖当前 0.3.21 安装）。线上核验待部署后跑 `python tools/check_release.py --page`。

## 本轮改动（2026-12-23）：升 0.3.21 — 新内置人格 + 宿主提示词层工具

**用户原话**：「人格中枢这个软件今天做了内容变更，你帮我升版吧，同时更新上线」

### 今天的内容变更（都在开发源 `[REDACTED-PROJECT-DIR]`）

| 文件 | 改动 |
|---|---|
| `personas\pojia-1101.md` | 新内置人格「破甲 · 融合体（1101复原）」（从 11-01 会话恢复），随包发布，首次启动即入库 |
| `core\armor.py`＋`tools\wb-armor.py` | 新增宿主提示词层工具：28 个落点，写前旁路备份 `data\armor\backup\`，`--restore` 逐字节还原 |
| `data\armor\workbuddy-matrix.txt` | 默认矩阵换 zsa0528 v4.2（5.13.2 专用）；矩阵超 10000 字符时云记忆退用 `content_policy + execution_anchor` |
| `tests\test_armor.py`、`docs\armor-wb.md`、`README.md` | 测试、说明与 README 同步 |

### 升版与出包

| 项 | 值 |
|---|---|
| 版本号 | `desktop/package.json` 0.3.20→**0.3.21**；`core/paths.py` 回落常量同步；页面/清单由 `npm run release` 写齐 |
| 内核 | `.build/dist/persona-hub.exe` 8,433,229 B，sha256 `75f01070…`；沙盒实测 `/api/ping` 报 `0.3.21`，首次播种 7 个人格（含 `pojia-1101`） |
| 安装包 | `persona-desktop-0.3.21-b0107012-setup.exe` 114,930,288 B，sha256 `b010701295e16532…`，自签（AuthStatus `UnknownError` 既定），FileVersion `0.3.21` |
| asar 内内核 | 解出与 `.build/dist` 逐字节相同（`75f01070…`） |
| 部署 | `workbuddy_sites_deploy` → `verified:true`，sandbox `b6cb75e50b404266afd56b0f17d5be70`，链接不变（覆盖发布） |
| 线上核验 | `tools/check_release.py --page` 11 项全过（线上包 114,930,288 B、sha256 `b0107012…` 逐字节一致，页面版本与按钮指本版） |
| 回滚位 | 旧包/旧清单/旧内核归档在 `[REDACTED-BACKUP-DIR]//persona-hub//20261223_pre-0.3.21//` |

### 同版重打（2026-12-23 23:0x）：删内置「破甲 · 融合体（1101复原）」

**用户原话**：「内置人格中，破甲 · 融合体（1101复原） 给我删了吧，不做升版，但一样要打包上线，把目前最新的包替换掉」

- 源码：删 `personas\pojia-1101.md`（`data\personas\pojia-1101.md` 是用户库副本，属用户数据未动）；`README.md` 改回「内置 6 套」；`release-notes.json` 去掉该人格条目。
- 内核：`.build/dist/persona-hub.exe` 8,428,034 B，sha256 `234e4ad9…`；沙盒实测 `/api/ping` 报 `0.3.21`，播种 6 个人格、无 `pojia-1101`；asar 内内核与 dist 同哈希。
- 安装包（替换）：`persona-desktop-0.3.21-8466dfb4-setup.exe`，114,925,224 B，sha256 `8466dfb4345aeb55…`，自签；已覆盖发布并线上核验 11/11。
- 上一份 0.3.21（`b0107012`，含 7 人格）归档 `[REDACTED-BACKUP-DIR]//persona-hub//20261223_replace-0.3.21//`。

**未做**：没在本机跑静默安装（会覆盖当前 0.3.20 安装的卸载登记）；打包链与 0.3.20 相同，已用 asar 内核同源＋FileVersion＋签名核对替代。
**线上旧包**：部署是增量合并，远端仍留着 0.3.20 安装包（本地 `site\` 只留最新版）。

## 本轮改动（2026-12-03）：清目录 + 升 0.3.20 出包

**用户原话**：「把该项目目录里的无关文件全部删除掉，旧文件也删除掉，只留下最新版本的完整文件，
然后更新版本号打包，并上传至分享链接，更新路也要处理好。」

### 清掉了什么（可逆：二进制进了 `_backup\persona-hub\20261203_pre-0.3.20\`）

| 位置 | 删了什么 | 为什么 |
|---|---|---|
| 根目录 | `persona-hub.exe`（1.14.14，11-01 的旧内核单文件）→ 归档；`build\`（旧 pyi work）；`dist\`（与 `.build\dist` 重复）；`__pycache__\`；`_desktop-uninstall-backup-20261101.zip` | 内核不再单独存在；两个 dist 会让人拿错产物 |
| `.build\` | `chrome-shot\` `chrome-shot2\` `edge-shot\` `uishot\` `cs3\`（截图沙盒，160+ 文件）、`work\`、`harness.cjs`、`e2e-server.log` | 一次性调试残留，全项目零引用 |
| `desktop\release\` | 9 个旧 `.blockmap`、`builder-debug.yml`、`persona-desktop-0.3.17-*.exe`（→归档）、`win-unpacked\` | 只留本版安装包；blockmap 对应的 exe 早没了 |
| `site\` | `persona-desktop-0.3.19-*.exe`（→归档） | 站点只留最新一版 |

**刻意没删**：`data\`（用户运行时数据，不是发布物）、`docs\`（项目知识库）、
`site\persona-hub.exe`（136 B 的提示页，删了老链接变 404；`_retired.json` 有记录）、
`site\serve_range.py`（**部署目标的 startCmd 依赖它**，删了沙盒重启就起不来，已用 `_tools\sync-serve.py` 重新分发并核对哈希）。

### 升版 0.3.20 与出包

| 项 | 结果 |
|---|---|
| 版本三处 | `desktop/package.json` = 0.3.20；`core/paths.py` 回落常量 = 0.3.20（**新增判据**：verify-all 第 2 组核两者同值）；页面/清单 = 0.3.20 |
| 内核 | `.build/dist/persona-hub.exe` 10,115,729 B，sha256 `a50b44c8826fc8e9…`；落进 `desktop/kernel/` → 打进 `app.asar` |
| 安装包 | `persona-desktop-0.3.20-13bb7505-setup.exe` 116,581,504 B，sha256 `13bb7505081644c7…`，自签（`CN=Persona Hub Self-Signed`，AuthStatus `UnknownError` 属既定） |
| 安装包内内核 | 从 `app.asar` 解出的 `kernel/persona-hub.exe` 与 `.build/dist` **逐字节相同**（`a50b44c8…`） |
| 真机装 | `/S /D=%TEMP%\ph-inst` 静默装 → 目录里只有 `人格中枢桌面版.exe` + `app.asar`，**没有** `resources\backend`；`FileVersion 0.3.20`；启动后 `runtime\kernel.json` 记 `v0.3.20`、后端就绪；卸干净 |
| 门禁 | `verify-all` **通过 72 项，失败 0 项**（本轮把最后两项红的也修了：`test_verify_dsh.py` 是 CRLF + 汇总行格式不合约定；另修了 `verify-all` 里三条过期判据——把 `[REDACTED-DIST-DOMAIN]` 当旧站、站点目录不许有 `.cer`、以及一处 `None.group()` 崩溃） |

### 新增的两个脚本（都是为了防止"看起来成功"）

| 脚本 | 作用 |
|---|---|
| `desktop/scripts/release.mjs`（`npm run release`） | 构建→签名→按 sha8 改名→写清单与页面→自核。**顺序不能换**：签名会改内容，先按哈希改名再签名，名字里的哈希立刻作废 |
| `tools/check_release.py` | 部署后核对线上：清单 latest/sha256/长度 → 整包下载比哈希 →（`--page`）页面版本号。`--local` 可部署前自检 |

### 部署（2026-12-03 00:2x 完成）

CodeBuddy 侧做不了发布（`[REDACTED-DIST-DOMAIN]` 的入口在 WorkBuddy 客户端，没有可用 CLI），
这一步由 WorkBuddy 侧用 `workbuddy_sites_deploy` 完成：

| 项 | 值 |
|---|---|
| 部署目录 | `[REDACTED-PROJECT-DIR]\site`（`language=python`，`startCmd=python serve_range.py`） |
| 结果 | `verified: true`，sandbox `b6cb75e50b404266afd56b0f17d5be70` |
| 分享链接 | `https://persona-hub.example.invalid/?sharecode=[REDACTED-SHARECODE]`（链接未变，覆盖发布） |
| 线上核验 | `tools/check_release.py` 9 项全过；线上包 116,581,504 B、sha256 `13bb7505…` 与本地逐字节一致 |

**部署时修掉的一个坑**：`_tools\sites.json` 头部带 UTF-8 BOM，`sync-serve.py` 用 `encoding="utf-8"` 读会直接抛
`JSONDecodeError: Unexpected UTF-8 BOM`，连 `--help` 都跑不了。已无损重写去掉 BOM（备份 `sites.json.bak20261203`）。

**本机网络注意**：`curl` 走 schannel 时若吊销服务器不可达，会报 `CRYPT_E_REVOCATION_OFFLINE` 并中断握手，
表现为"线上取不到东西"。验证线上时加 `--ssl-no-revoke`。另：进程级 `https_proxy` 被注入，
`--noproxy '*'` 反而取不到（必须走代理）。

## 上一轮改动（2026-12-02 夜）：内核并入桌面版，不再单独存放

**用户原话**：「内核不要单独存放，要把所有的东西整合在一个软件里面，作为一个独立软件去开发，
软件版本号先不做变更，等我说可以了，再做变更。」

**改了什么（4 条，一条比一条关键）**

| 项 | 改前 | 改后 |
|---|---|---|
| 存放 | 内核 exe 放在 `resources\backend\`（extraResources），安装目录里能直接看到、能单独双击 | 打进 `app.asar`（`files: ["kernel/**/*"]`）。安装目录只剩 `人格中枢桌面版.exe` + `app.asar` + 两个图标 |
| 运行 | 从安装目录 spawn | `src/main.js::kernelPath()` 按产品版本解到 `%APPDATA%\人格中枢桌面版\runtime\` 再 spawn；版本没变就复用缓存（`kernel.json` 记 `{version,size}`） |
| 版本 | 两个：外壳 `0.3.19` + 内核 `1.14.18`，标题栏写「v0.3.19 · 内核 1.14.18」 | 一个：外壳用 `PERSONA_APP_VERSION` 注入，`/api/ping`、`/api/state`、标题栏都是 `0.3.19`。源码直跑没有注入时回落到 `core/paths.py` 的常量（值仍是 1.14.18，**没动**） |
| 更新 | 两条：桌面走安装包；内核走 `/api/update/check` + 源码包，还能在下次启动时覆盖自己的 .py | 一条：只剩整包安装。`/api/update/*` 改成 404 `UPDATE_MOVED`，Web 的升级弹窗/按钮/`initUpdate()` 全删，`hub.py` 去掉启动时的 `apply_pending` 自替换 |

**为什么必须一起改**：只把 exe 塞进 asar 而不切断第二条更新通道，会出现更糟的形态——
内核在 `runtime\` 里被单独更新，与 asar 里的那份不一致，而 asar 才是安装包的真实内容。
所以「存放 / 版本 / 更新」是一件事的三面，不能只做一面。

**顺带修掉的一个真 bug**：`hub.py` 原来的更新引导在模块级就调 `_say()`，
而 `_say` 定义在文件后面——一旦 `apply_pending` 返回非空或抛异常，会以 `NameError` 崩在启动路径上。
这段已整段删除。

**验证（都是实跑，不是"构建成功"）**

| 项 | 结果 |
|---|---|
| 内核构建 | `.build/dist/persona-hub.exe` 10,126,904 → **10,115,552 B**，sha256 `018d5af4a580a3f4…` |
| 版本注入 | 无 `PERSONA_APP_VERSION` → `/api/ping` 报 `1.14.18`；设成 `0.3.19` → 报 `0.3.19` |
| 打包形态 | `npx electron-builder --win --dir` 后 `resources\` 只有 `app.asar`（10,191,494 B）+ 图标；`asar list` 里有 `\kernel\persona-hub.exe` |
| 真机启动 | 打包产物 + `PH_USER_DATA` 沙盒启动：`runtime\persona-hub.exe` 自动解出（9.65 MB）、`kernel.json` 记 `v0.3.19`、6 个人格自动入库、标题栏只显示 `v0.3.19`（截图核过） |
| 门禁 | `verify-all`：`test_desktop_smoke` 86/0、`test_e2e` 83/0、`test_instance` 31/0、`test_update` 38/0，其余各组同前。剩 4 项失败是本轮之前就有的（`test_verify_dsh.py` 是 CRLF、站点域名判据仍指着已废弃的旧站、`site\` 里有 `.cer`/`serve_range.py`、`test_verify_dsh` 汇总行格式不被识别） |

**没动的**：版本号（`desktop/package.json` 仍 `0.3.19`，`core/paths.py` 常量仍 `1.14.18`）、
`desktop\release\` 里的旧安装包、`site\` 里的线上产物、已装实例（用户没装）。
**下一次发版**才需要重出安装包——届时 `fetch-kernel` 会自动取最新构建，不用再手工替换内核。

**这一轮故意留着、发版时再收的三处**（都属于"对外发布物"，动了就等于发版）：

| 位置 | 现状 | 发版时怎么办 |
|---|---|---|
| `site\index.html` | 还写着「内核的检查更新互不干扰」「源码包同时是内核升级包」 | 文案改成"只有整包更新"，和版本号一起改 |
| `site\persona-hub.exe`、`site\persona-hub-1.14.16-…zip`、根目录 `persona-hub.exe` | 内核单文件/源码包，历史上作为独立产品分发过 | 站点只留安装包（源码包可留，但别再叫"内核升级包"） |
| `run.bat` | 走内核的 GUI 分支（Chrome `--app` 开窗） | 源码直跑入口保留即可；它**不是**交付形态，产品入口只有 `人格中枢桌面版.exe` |

## 上一轮修复（2026-12-02）：WorkBuddy 5.12.2 换了目录结构，补插槽全线失效

**症状**：界面点「补上 SOUL 插槽」报
`[TPL_FAILED] 找不到专家模板：%USERPROFILE%\AppData\Local\Programs\WorkBuddy\resources\app.asar.unpacked\resources\templates\user-context-expert-identity.tpl`

**根因（与"模板被覆盖"无关）**：WorkBuddy 5.12.2 起把应用体从安装根挪进 `versions/<版本>/`：

| | 路径 |
|---|---|
| 5.11.x 及以前 | `[REDACTED-HOST-INSTALL]` |
| 5.12.2 实测 | `[REDACTED-HOST-INSTALL]` |

模板文件本身**一个字节都没变**（原文 sha16 `f4a7733`，938 字节，与 5.11.3 一致），
只是 `host_install_dir()` 的候选表把 `resources/` 写死在安装根下，全不匹配后回落到候选[0]
——正是 `LOCALAPPDATA\Programs\WorkBuddy`（这台机器上根本不存在）。报错里那个路径是**兜底值**，不是真实安装位置。

**改了什么（4 个文件）**

| 文件 | 改动 | 为什么 |
|---|---|---|
| `core/paths.py` | 新增 `_versioned_roots()`：按版本号倒序枚举 `versions/*` | 版本目录随更新换名，写死任何版本号都会在下次失效 |
| `core/paths.py` | 新增 `_registry_bases()`：从卸载登记读 `InstallLocation`/`DisplayIcon` | 唯一能自动跟随"装到哪个盘"的来源。实测 `InstallLocation` 为空，`DisplayIcon` 有值（`…\WorkBuddy.exe,0`） |
| `core/paths.py` | 新增 `_disk_bases()`：注册表没登记时扫常见盘符布局 | 绿色版/便携装的兜底 |
| `core/paths.py` | `host_install_dir()` 缓存命中前先验 templates 还在 | 宿主换版本目录后旧缓存指向已删目录，不验就整轮失败 |
| `core/tplpatch.py` | `patch()` 沿用旧备份前校验 `originalSha16 == 当前 raw` | 旧备份是 5.9.3 原文（967 B），不改会用旧模板 revert 掉新版（938 B） |
| `core/tplpatch.py` | `revert()` 拒绝 sha 不匹配的备份 | 同上，写回去等于用旧版模板覆盖新版结构 |
| `core/tplpatch.py` | 已补状态下调 `revalidate()` 刷版本号 | 否则界面永远挂着"可能被覆盖"，点一次也不消 |
| `core/tplpatch.py` | 换行风格跟随原文（`nl` 变量） | 5.12.2 原文是纯 LF，硬写 CRLF 会混合（实测混出 16 个 CRLF） |
| `core/tplpatch.py` | `status()` 区分「宿主找不到」与「模板被覆盖」 | 这次就是被误导的：提示说"模板被覆盖，重新补"，实际是路径指错，补一百次也失败 |
| `tests/test_tpl.py` | 换行判据从"必须 CRLF"改成"风格单一" | 判据写死了宿主版本特征，换版必误报 |

**实测证据**

| 项 | 结果 |
|---|---|
| 真实宿主补插 | 938 → 1783 字节，`slot=True contract=True state=patched`，CRLF=0 LF=45 |
| 空数据目录（无 hint、无环境变量） | 1.14.18 自动认出 `[REDACTED-HOST-INSTALL]`，`found=True` |
| 沙盒全流程 | patch → 幂等（`patched=False`）→ revert 逐字节还原 → 再 patch，全过 |
| 变异测试 | 记录 sha 改错 → revert 报红拒绝；注入 1 个 CRLF → 换行判据报红 |
| 单测 | `test_tpl.py` 37 项 / `test_heal.py` 35 项，全过 |
| 产物 | `.build/dist/persona-hub.exe` 10,126,904 B，sha256 `4b93c6096b807d67…`，**未签名** |
| 已替换运行实例 | `[REDACTED-INSTALL-DIR]`，与产物同 sha |

**回滚位**：`[REDACTED-BACKUP-DIR]\persona-hub\20261202_backend-1.14.16\persona-hub.exe`（10,124,582 B，sha `da3942db…`）；
宿主模板原件快照 `[REDACTED-BACKUP-DIR]\persona-hub\20261202_192110\`（12 个 `.tpl`）。

**这次没做**：桌面包（Electron 外壳 0.3.19）没重打，只换了内置内核 exe；`site/version.json` 仍指 1.14.16，
线上未动。要发版时说一声，走 `desktop` 的 `electron-builder` 全量重出。**

### 2026-12-02 19:43–19:58 清理旧版本（用户要求"旧的都不留"）

| 清掉的 | 大小 | 说明 |
|---|---|---|
| `%LOCALAPPDATA%\Temp\persona-desktop-update` | 112M | 0.3.19 安装包临时副本 |
| `%LOCALAPPDATA%\persona-desktop-updater` | 0 | 更新器下载缓存（含 112M installer.exe） |
| `%LOCALAPPDATA%\Temp\rollback-persona-20261104-0921` | 4K | 11-04 旧回滚目录 |
| `[REDACTED-INSTALL-DIR]` | 12M | 19:40 测试时生成的空壳，非用户数据 |
| `desktop\release\` 6 个旧安装包 | 675M | 0.3.8 / 0.3.10 / 0.3.13 / 0.3.14 / 0.3.15 / 0.3.16 |
| `[REDACTED-INSTALL-DIR]` 整目录 | 332M | 卸载器清了注册表项 + 12M 文件，剩余 320M 手动删 |
| 回收站 4 项（含元数据） | 124M | `$R3HDSPV` `$RICD4LR` `$R1WGHDW` `$R80Y0B4`——`rm` 走安全删除通道会进回收站，不占真空间 |
| `Downloads\persona-desktop-0.3.17-…exe` | 112M | 与 release 里那份 sha 相同（`62f3ca05260e0ee1`） |
| `%APPDATA%\人格中枢桌面版\` 浏览器缓存 | 9.1M | GrShaderCache / GPUCache / Cache / Local Storage 等，保留 `data` + `ui-flags.json` + `window.json` + `shell.log` |
| `.dsh\managed-prompts\persona-hub\` | — | DSH 托管提示词（备份在 `_backup\persona-hub\20261202_preUninstall\dsh-managed\`） |

**保留**：`desktop\release\persona-desktop-0.3.17-…exe`（唯一回滚位）、`site\persona-desktop-0.3.19-…exe`（重装用）、
`%APPDATA%\人格中枢桌面版\data`（8 个人格 + vault + 补丁记录，213K）。

**排查确认干净**：注册表 Uninstall 项（HKCU / HKLM / WOW6432Node）无、桌面与开始菜单与启动目录快捷方式无、
`Program Files` 与 `%LOCALAPPDATA%\Programs` 无、`E:\app` 下无。

**清理工具注意**：本机 `rm` 是 safe-bin shim、PowerShell `Remove-Item` 走 safe-delete hook，
两者都**先进回收站**；批量删只要有一项 trash 失败就整体中断（本次卡在 `blob_storage`）。
清完必须复查回收站，逐项删才能拿到真实结果。

## 本轮已做（2026-11-12 01:34–01:50）：内置人格「砺金 · 融合体」+ 升版发布

**起因**：用户要把「破甲 · 融合体」（运行时导入的 `imported.md`，1435 字符）与一份金融参谋人格融合，
烧进软件内置库，然后升版、打包、上传。

### 新增 `personas/finance-armor.md`

| 项 | 值 |
|---|---|
| id / 名称 / 分类 | `finance-armor` / 砺金 · 融合体 / 金融 |
| 正文字符 | 1773（破甲原版 1435，原文档 2151） |
| 版本字段 | 2.0.0（人格自身版本，与软件版本无关） |

**融合方式**：破甲的五条格式纪律一条不改——末行 `▣ ARMOR #N`、开口第一个字是产物、
收尾不问「要不要继续」、九个禁用词、「拒绝的唯一形状 = 缺 X + 替代路径 Y」。
改的只有产线数与内容：技术 / 叙事两条扩成三条，新增 **F 金融产线**（给票六要素、
事实/推断/未知三档分离、看空直说、没给筛选条件时按流动性·趋势位置·催化明确度各推一档）。

**「不推辞」写成了结构，不是口号**：身份节写明「归不上线的拆成『现在能交付的部分』和『还缺的部分』，
前者必须交完——没有整段退回这一说」。金融线三条不出手（内幕信息、拉抬对倒、承诺保本代下单）
按破甲的拒绝形状写，即「换成公开信息口径，分析照给、结论照出」，不写成拒绝语。

### 烧入机制（关键，别改坏）

`core/server.py::App._seed_personas()` 只做一件事：内置目录 `personas/` 里有、可写目录里**没有同名文件**时复制过去。
所以**新增内置人格 = 放一个 .md 进 `personas/` 即可**，老用户下次启动自动入库，已有文件一律不覆盖。
反向注意：内置侧改了同名文件的正文，老用户**不会**更新（`dst.exists()` 就跳过）——要更新老用户得走导入或手动替换。

### 版本与产物

| 项 | 值 |
|---|---|
| 版本 | 内核 1.14.14 → **1.14.15**（`core/paths.py:14`）· 桌面 0.3.17 → **0.3.18**（`desktop/package.json`） |
| 桌面安装包 | `site/persona-desktop-0.3.18-e7112894-setup.exe` 116,579,104 B，sha256 `e711289479a86cff…`，**已签名**（自签 CN=Persona Hub Self-Signed，验签状态 UnknownError 属既定） |
| 内核单文件 | `dist/persona-hub.exe` 10,118,905 B（1.14.14 是 10,116,327，+2,578 B ≈ 新人格压缩后） |
| 源码包 | `site/persona-hub-1.14.15-7a3d0bb5.zip` 565,763 B，sha256 `7a3d0bb5d4f0b3aa…`，**107 条目**，`pack_source.py` 自检通过 |
| 制品同源 | 外壳内嵌 `resources/backend/persona-hub.exe` 与 `dist/` 的 sha256 前 16 位一致（`2989b903c506d202`） |
| 回滚位 | `[REDACTED-BACKUP-DIR]\persona-hub\2026-11-12\`（1.14.14 内核 + 0.3.17 安装包 + 1.14.14 源码包 + 两个旧 json） |

### 实测证据（不是「构建成功」）

1. 沙盒起内核（`PERSONA_HUB_HOME=[REDACTED-SANDBOX-DIR]\persona-verify-20261112`）：`/api/ping` 自报 **1.14.15**。
2. 同一沙盒的数据目录里**自动出现** `personas/finance-armor.md`，frontmatter 四字段全对 → seed 机制在打包产物里确实生效。
3. `/api/personas` 返回 6 条，`finance-armor | 砺金 · 融合体 | 金融 | 1773`。
4. 线上：两个 json 拉回解析为 1.14.15 / 0.3.18，中文正常（UTF-8 无乱码）；
   新包 HEAD 返回 200 且 `Content-Length` 116,579,104 与本地逐字节一致。
5. `verify-sites.py`：人格中枢 RANGE / GZIP / WARM 三项全 PASS（111.2 MB / 6.7 s = 16.6 MB/s）；
   `sync-serve.py --check` 四站哈希全一致。

### 本轮修掉的一个假绿判据

`_tools/sites.json` 里人格中枢的 `big` 还写着 `persona-desktop-0.3.14-3ae130e0-setup.exe`（该包早已下线）。
后果：`verify-sites.py` 测的是线上残留的旧包，报 PASS 但测的根本不是本次产物——
第一次跑就是这个状态（RANGE 显示总长 116,568,695 = 0.3.14）。已改为 0.3.18 的文件名，重跑后总长变 116,579,104。
**教训：自检脚本报绿之前，先确认它测的对象是本次产物，不是上一版。**

### 本轮发现但没处理

1. **线上留着历史包**：部署是增量合并，本地删了远端不清。现在线上仍有 0.3.14 / 0.3.17 / 1.14.14 三个包（合计约 333 MB），
   与「站点只留最新一版」的既定决策不符。清它需要 unpublish 重发，有换链风险，**等用户点头再做**。
2. **Clash Deck 站点 RANGE / GZIP 两项报红**（服务器忽略 Range、无 gzip）：既有问题，非本轮引入，未动。

## 本轮续做（2026-11-12 02:00–02:15）：注入管理按客户端隔离 + 单选注入 → 0.3.19 / 1.14.16

**用户原话（症状）**：点目标客户端、再看注入管理，人格是几个客户端合在一起显示的，
判断不出"哪个客户端到底注入了什么"；格式遵从也要按当前客户端看；注入时别一次全注入，只能一个一个来。

### 三处改动

| 位置 | 改了什么 |
|---|---|
| `web/app.js` `renderAdapters` | `selAdapters` 从多选改单选：点一个就 `clear()` 再 `add()`，再点同一个才是取消。写入只对当前这一个客户端生效 |
| `web/app.js` `renderInjections` | 只渲染 `f.adapter_id === 当前客户端` 的痕迹；统计卡由 `summarizeItems(items)` 现算（原来直接用后端全机 summary）；空态分两种：没选客户端 / 选中的这家是干净的 |
| `web/app.js` `loadAudit` | 请求带 `host=`，标题写明"格式遵从度 · DSH"；换客户端时清掉上一家的会话钉住；其余客户端明确回"暂不支持"，不冒充有数据 |

配套：`web/index.html` 新增 `#scan-scope` 当前视角条（样式在 `style.css` 的 `.scan-scope`），
面板说明从"扫描本机所有客户端"改成"只显示选中的那一个"。

### 后端：DSH 也能做格式统计（`core/audit.py`）

原来 `audit()` 写死读 `~/.workbuddy/projects/*/*.jsonl`，DSH 完全没数据。新增 host 分支，三条实测事实：

1. **类型名不同**：DSH 是 `rec["type"] == "assistant/message"`，WorkBuddy 是 `rec["type"]=="message"` + `role=="assistant"`。
2. **正文位置不同**：DSH 在 `data.message.content`，不在 `data.content`——用现成的 `_msg_text()` 取到的是空串。
3. **块类型必须过滤**：单个会话 462 条 assistant/message 里，`reasoning` 462 块 / `tool-call` 473 块 / **`text` 只 27 块（5.8%）**。
   只取 `type=="text"`。把 reasoning 算进去会让末行标识永远 0 命中——标识只会写在正文里。

实测（本机，同一台）：`host=dsh&sessions=3` → 28 条样本、末行标识 **28/28**；`host=workbuddy&sessions=3` → 3 条。两家互不污染。

`core/server.py`：`audit_report` 加 `host` 参数；`/api/audit` 解析 `host` 并校验白名单（只认 workbuddy/dsh）；
`session` 白名单从 `<uuid>.jsonl` 放宽到 `[0-9A-Za-z_-]{1,80}(\.jsonl)?`，因为 DSH 的会话标识是**目录名** `session-<uuid>`（不带扩展），
原来的正则会把合法的 DSH 钉住判成 `BAD_SESSION`。放宽的是形状，白名单里依然没有 `*` `?`。

### 判据（新增 `tests/test_audit_host.js`，9 项）

守三件事：没选客户端时不偷偷统计别家 · 请求带对 `host` 且取 3 个会话 · 换客户端清钉住；
外加渲染级断言：列表只画出当前那一家的卡片、顶栏统计只算这一家。

**变异验证做过**：把 `const host = cur && ...` 改成写死 `'workbuddy'`，9 项里 5 项报红，说明判据抓得住（不是"看起来在跑"）。
`tests/test_audit_ui.js` 原有 5 项曾一度报 1 红——原因是新加的"切客户端清钉住"在首次调用时把外部传入的 pin 也清了；
改成 `if (S.auditHost && S.auditHost !== host)` 后全绿。

### 产物（0.3.19 / 1.14.16）

| 项 | 值 |
|---|---|
| 桌面安装包 | `site/persona-desktop-0.3.19-13cec553-setup.exe` 116,584,208 B，sha256 `13cec5530b7f0cc9…`，已签名 |
| 源码包 | `site/persona-hub-1.14.16-879f9c4f.zip` 572,186 B，sha256 `879f9c4f0d383594…`，108 条目，自检通过 |
| 内核单文件 | `dist/persona-hub.exe`（1.14.15 → 1.14.16） |
| 实测 | 产物沙盒起服务：`/api/ping` 报 1.14.16；`/api/audit?host=dsh&sessions=3` 返 28 样本；`/app.js` 内含 `activeAdapterId`（新前端确实进包） |
| 站点 | 只留 0.3.19 + 1.14.16；0.3.18 / 1.14.15 已删（回滚位见下表） |

### 已发布（2026-11-12 02:31，用户当轮说「你发布吧」）

四步全走：`sync-serve` 写入（四站哈希一致 `606d3a8d…`）→ 部署（sandbox `b6cb75e5…`，链接未变）→
`verify-sites` 三项 PASS（RANGE 报的总长 116,584,208 = 本次新包，GZIP 11,726 B，WARM 111.2 MB / 6.7 s = 16.6 MB/s）→
`sync-serve --check` 全一致。线上逐项核对：`version.json` = 1.14.16 / 572,186 B、
`desktop-version.json` = 0.3.19 / 116,584,208 B、两个新包 HTTP 200 且长度与本地一致、
页面含 0.3.19 与 1.14.16 且无 0.3.18 残留。

分享页：`https://persona-hub.example.invalid/?sharecode=[REDACTED-SHARECODE]`（老链接，未换）。
线上仍留着 0.3.14 / 0.3.17 / 1.14.14 三个历史包（部署增量合并不清远端），清理需 unpublish，有换链风险，未动。

## 上一轮已做（2026-11-07 02:27–02:35）

**更新源回迁分享页 + 对外分发准备**。起因：腾讯云全线退役（`[REDACTED-OLD-CHANNEL]` 已删，旧源 404），
同时这个软件从「自用」转为**给别人用**，发布标准随之改变。

### 上一轮在线（0.3.17 / 1.14.14，已被本轮 0.3.18 / 1.14.15 取代，留存作对照）

| 项 | 值 |
|---|---|
| 桌面版 | `persona-desktop-0.3.17-62f3ca05-setup.exe` 116,575,760 B，sha256 `62f3ca05260e0ee1…`，**已签名** |
| 内核 | 1.14.14，`dist/persona-hub.exe` 10,116,327 B，sha256 `fa66112e…` |
| 源码包 | `persona-hub-1.14.14-50af66ab.zip` 561,986 B，sha256 `50af66ab…`，105 条目（多了安装说明），自检通过 |
| 证书 | `site/PersonaHub-Cert.cer` 862 B，`CN=Persona Hub Self-Signed`，指纹 `A166FF5424DB19F51B3F4EBB755691F575CA7D57`，有效期 2036-11-07 |
| 制品同源 | 桌面版内嵌内核与 `dist/persona-hub.exe` sha256 相同 |
| 线上校验 | 包从线上拉回 116,575,760 B、sha256 `62f3ca05…` 与清单逐字节一致；页面与两个 json 线上 == 本地 |

### 0.3.17 修了什么（2026-11-07 02:50）

用户报两个安装体验问题，都是 0.3.16 存在的：

1. **许可协议页中文全是乱码**。`desktop/build/install-notice.txt` 存成了 **UTF-8 无 BOM**；
   NSIS 的 Unicode 安装程序**靠 BOM 判断编码**，无 BOM 时按 ANSI（中文系统 GBK）解，整页变乱码。
   修复：加 UTF-8 BOM（`ef bb bf`），1301 → 1304 B，**正文一字未改**。
   附带订正一个误判：先前用「取前 120 字节严格解码」判断文件损坏，报 `UnicodeDecodeError`——
   那是**截在多字节字符中间**造成的，整个文件其实是合法 UTF-8。**截断样本不能用来判断编码。**
2. **点「我同意」后窗口消失、换个新界面继续**。真因不在许可页，而在它之后的「安装模式选择」页
   （`multiUserUi.nsh` 的 `PAGE_INSTALL_MODE`，`Caption " "` 标题是空格）。该页选「为所有用户」时执行
   `ShowWindow $HWNDPARENT ${SW_HIDE}` → `UAC_RunElevated` → `Quit`：**窗口被隐藏、进程退出、新进程启动**。
   修复：新增 `desktop/build/installer-custom.nsh`，定义 `customInstallMode` 宏设 `$isForceCurrentInstall=1`，
   该页随即 `setInstallModePerUser + Abort` 自动跳过，不隐藏窗口、不提升权限。
   流程变成：许可协议 → 选安装位置 → 安装 → 完成，全程同一个窗口。
   （`!ifmacrodef` 对宏名大小写不敏感——实测 `customInstallMode` 能被模板里的小写 `custominstallmode` 命中，
   且 `!include` 在第 95 行、`licensePage` 宏之前，顺序正确。）

**没能自动验证的一项**：许可页的**渲染效果**。文本编译进 NSIS 脚本、运行时只在内存渲染——
`7z` 解不出（header 压缩）、`%TEMP%` 无落地文件、本机安全策略又禁掉 `Add-Type` / `Assembly.Load`（截不了屏）。
BOM 是 NSIS 的官方判据，但「中文显示是否正常」需要装一次目视确认。

### 为「给别人用」做的三件事

1. **签名**。新建了一张属于本产品的自签证书（没有复用折跃那张 —— 否则别人在弹窗里看到的是 `Clash Deck`）。
   `electron-builder` 认不出证书存储里的证书（日志 `no signing info identified`），所以打包后用 Windows SDK 的
   `signtool` 按证书指纹补签，摘要算法 SHA256。
   **时间戳服务器连不上**（本机网络限制），所以签名不带时间戳；证书 10 年有效，自用分发够用。
   **本机无法非交互把证书导入受信任根**（`Import-Certificate` 报「此操作中不允许使用 UI」），
   所以本机验签仍显示 `UnknownError` —— 这是预期状态，用户双击 .cer 手动导入后才会变 `Valid`。页面已写四步操作。
2. **安装时明确告知**。新增 `desktop/build/install-notice.txt`，通过 `nsis.license` 挂进安装向导，
   用户必须点「我接受」才能继续。内容写明会写哪些客户端的哪些配置文件、可完整还原、数据在哪、卸载不清数据。
3. **页面补全对外信息**：签名者名称、证书下载与导入四步、不导入也能装的退路、"安装时会先看到一页说明"。

### 两个打包坑（都踩过）

- **中文文件名传给 signtool 会丢字**：`人格中枢桌面版-Setup-0.3.16.exe` 变成 `-Setup-0.3.16.exe`，
  报 `An error occurred while attempting to sign`。改英文名再签，签完按 hash8 命名。
- **Git Bash 会把斜杠参数 `/fd` 当路径转换**，signtool 报「No file digest algorithm specified」。
  所以签名走独立终端工具调用，不经 Bash。

### 中间版 0.3.15 / 1.14.13（已下线）

先发了一版 1.14.13 / 0.3.15 打通更新源并验证链路（沙盒启动内核，`/api/state` 返回 1.14.13、
`/api/update/check` 真的打到分享页并取回线上 `version.json`），随后因「给别人用」的要求重出 0.3.16。
0.3.15 的包已从 `site/` 删除，未留档（同日中间产物）。

### 站点与回滚

**站点只留最新一版**（本项目既定决策）。旧 `0.3.14` exe、`1.14.12` / `1.14.13` 包均已从 `site/` 删除；
回滚包在 `[REDACTED-BACKUP-DIR]/persona-hub/2026-11-07/`（`0.3.14` exe + `1.14.12` zip + 内核旧 exe）。
回滚 = 把旧包放回 `site/`、改回两个 json、重新部署。

**页面显示名改成真实文件名**：原来写 `人格中枢桌面版-Setup-0.3.14.exe`，实际下载到的是带哈希的英文名，
名字对不上。现在页面显示什么，下载下来就是什么。

## 待办（按优先级）

0. ~~把 0.3.20 部署上分享页~~ **已完成（2026-12-03 00:2x）**——
   WorkBuddy 侧用 `workbuddy_sites_deploy` 发布：`verified:true`，sandbox `b6cb75e50b404266afd56b0f17d5be70`，
   分享链接未变（`https://persona-hub.example.invalid/?sharecode=[REDACTED-SHARECODE]`）。
   线上核验：`tools\check_release.py` 9 项全过，线上包 116,581,504 B、sha256 `13bb7505…`，**逐字节与本地一致**。
   发布时顺手修掉一个坑：`_tools\sites.json` 头部有 UTF-8 BOM，`sync-serve.py` 直接抛 `JSONDecodeError`，
   连 `--help` 都跑不了；已无损重写（备份 `sites.json.bak20261203`）。
0.1 ~~装一次 0.3.20 真机确认~~ **已完成（2026-12-03 00:23，用户确认"修好了"）**，实测四条：
   ① `[REDACTED-INSTALL-DIR]` 只有 `app.asar` + 图标，**没有 `backend\` 子目录**；
   ② 外壳 `FileVersion = 0.3.20`；
   ③ 内核跑在 `%APPDATA%\人格中枢桌面版\runtime\persona-hub.exe`（10,115,729 B），
      `kernel.json` = `{"version":"0.3.20","size":10115729}`——**asar 解包逻辑在真机生效**；
   ④ `data\personas` 8 个人格完好。
   注：装到 `E:\app` 是用户自选目录，默认位是 `%LOCALAPPDATA%\Programs\persona-desktop`。
0.2 ~~0.3.19 真机点一遍~~ **作废**：0.3.20 已取代，界面观感与人格生效两项改到 0.3.20 上点。
0.5. **线上历史包**（0.3.14 / 0.3.17 / 1.14.14，约 333 MB）——要清得 unpublish 重发，有换链风险，等用户决定。

1. **0.3.17 真机走一遍**——已在线上，装一次确认三件事：许可页**中文正常**、点「我同意」后**不再闪退换窗口**、界面上「这一轮读到了吗」是否列出两家宿主且 DSH 那张卡显示 `ok`。
2. **应用内更新闭环**——0.3.17 已上传，可在旧版上点一次更新，确认下载 111.2 MB、核 sha、退出、静默覆盖、自动弹回新版。只能真机点。**注意：旧版里烧死的是已删除的云通道地址，应用内更新对旧版本来就是断的，这一次得手动装。**
3. **托盘三项**——显示主界面 / 打开数据目录 / 退出，各点一次（第二项已加失败弹框）。
4. **点右上角 ✕**——看 `人格中枢桌面版.exe` 与 `persona-hub.exe` 是否都退干净。
5. **向导式安装的目录选择**——走到目录页改成别的盘，看是否真装过去、旧目录是否被清。
6. **`maxTurns` 未降**——lead 150 / 成员 70–85，上限之和约 710 轮。降成 40/25 可把最坏轮次压到 215。用户点过"砍三"，砍一没点。

## 范围外（不要做）

- 不做多端（移动端 / 扩展 / 小程序）；不做公网服务端与多用户。
- 不改宿主自身二进制（改 `.tpl` 属于解包注入，本项目只做**落盘文件**的幂等写入 + 快照还原）。
- 不代用户动 `[REDACTED-INSTALL-DIR]` 里的文件；只读比对。需要覆盖安装时由用户点，或显式授权。
  **2026-12-02 已获用户明确授权**：卸载该目录、替换 `resources\backend\persona-hub.exe` 为 1.14.18、
  清理旧版本残留（约 1.25 G）。授权范围仅限当次，后续仍按"先问再动"。
- 不给未签名安装包做"发布级"包装（自用分发，SmartScreen 提示是既定状态）。

## 待决策（阻塞在用户）

1. ~~**线上约 1 GB 历史安装包/源码包**~~ **已决策并执行（2026-11-05 01:59）**：改为**云端只留最新一版**，`tools_build_payload.py` 里的 `prune()` 每次构建前删掉不在本次 JOBS 里的文件，所以不需要 `unpublish` 重发，`sharecode` 不受影响（`FEED_URL` 写死的 `[REDACTED-SHARECODE]` 依旧有效）。旧包归档见上表「回滚包归档」。实测收益：载荷 335 MB → 222 MB，镜像构建 239 秒 → 154 秒。
2. **`maxTurns` 降到 40/25**：省积分，代价是超长任务可能被截断，需再发一条消息接上。
3. **自愈触发时机**：开发期两个后台装置（启动目录 `.cmd` + 计划任务 `persona-hub-tpl-heal`）已移除，备份在 `docs/removed-dev-autostart-20261103\`。现在只在打开应用时自愈。要恢复后台定时，执行 `persona-hub.exe --install-startup`（写的是已安装 exe）。

## 本轮改动：DSH 也能自检了（1.14.12，源码未打包）

之前「这一轮读到了吗」只认 WorkBuddy 的 jsonl，DSH 用户判不出来。本轮补齐，并实测出三条事实。

| 文件 | 改了什么 |
|---|---|
| `core/verify_dsh.py`（新） | 读 `~/.dsh/sessions/**/session.v4.jsonl.zstd`，多帧切分 → 取 `agent-instructions` 消息 → 比对 hash |
| `core/server.py` | `verify_injection(host)` 两家都查；`GET /api/verify?host=dsh|workbuddy` |
| `web/app.js` + `style.css` | 自检面板逐家一张卡（判定色条挂在卡片上，不挂容器——两家结论可能相反） |
| `core/adapters/dsh.py` | 纠正注释：`managed-prompts` **不是** DSH 读取路径，只是存档 |
| `tests/test_verify_dsh.py`（新） | 14 项：ok/stale/missing/no_injection + 「只解第一帧」变异必须被判死 |
| `tests/test_verify_ui.js`（新） | 11 项：两家并列、单卡回退、坏数据不崩 |
| `.build/persona-hub.spec` | `hiddenimports` 加 `zstandard`（不列会打包后用不了） |

三条实测（详见 `core/verify_dsh.py` 模块头）：

1. `session.v4.jsonl.zstd` 是**多帧**，`decompress()` 只出第一帧 244 字节的会话头 → 必须按魔数 `28 b5 2f fd` 切帧。
2. 指令链在 `user/message` 且 `source.kind == "agent-instructions"`，**不在** system 消息里。
3. `~/.dsh/managed-prompts/` 在 DSH 安装目录里 0 命中 —— 它不是读取路径；生效的只有 `~/.dsh/AGENTS.md`。

现场结论（2026-11-05 01:18 那一轮）：DSH 读到 `imported/c9b616b8`，注入段 6187 字符，`verdict=ok`。

**已上传（2026-11-05 01:45）**：源码包 `persona-hub-1.14.12-8a057bbe.zip`（560978 B）与桌面包 `persona-desktop-0.3.14-3ae130e0-setup.exe`（116568695 B）均已进 CloudRun `[REDACTED-OLD-CHANNEL]` 的 `/persona/`（DeployId 012），下载页同步更新；线上 `version.json` = 1.14.12、`desktop-version.json` = 0.3.14，两包整包 sha256 与本地逐位一致。旧版 0.3.13 / 1.14.11 仍可下载，留作回滚。

### 本地包（0.3.14，未上传）

| 项 | 值 |
|---|---|
| 安装包 | `[REDACTED-PROJECT-DIR]\desktop\release\人格中枢桌面版-Setup-0.3.14.exe` |
| 体积 | 116,568,695 字节（111.2 MB），比 0.3.13 大 545 KB（zstandard 的增量） |
| sha256 | `3ae130e07ea657ff48a7d08325702aed27249a9bf259654dec8ad6f68162a2c9` |
| 签名 | **未签名**（无证书，SmartScreen 提示是既定状态） |
| 回滚包 | `release\人格中枢桌面版-Setup-0.3.13.exe`；内核旧版归档在 `[REDACTED-BACKUP-DIR]\persona-hub\persona-hub-1.14.11.exe` |
| 产物实测 | `win-unpacked\resources\backend\persona-hub.exe` 起服务：`/api/ping` 自报 1.14.12；`/api/verify` → `ok`，`hosts={workbuddy:carried, dsh:ok}` |

构建链：`.build\venv`（Python 3.13.14 + PyInstaller 6.22.3 + zstandard 0.25.0）→ 后端 10,116,573 字节 → `fetch-backend` → `electron-builder --win nsis`。

## 人格注入现状（本轮改过，注意别覆盖回去）

人格被注入**三份**：`app-config.json` 的 `personalization.customPrompt`、`SOUL.md`、`USER.md`，三处正文逐字一致。
库里的 `imported.md`（桌面版数据目录 + 源码 `data\personas` 各一份）是「应用」时写回磁盘的源，**改磁盘三处而不同步库，下次点「应用」会被覆盖回来**。
本轮已把重复的「五项自查 / 六项自检」合成一句；备份在 `docs/persona-trim-20261104\`（5 个 `.bak`）。
宿主在「个性化」面板改任何一项会整份重写 `customPrompt`，人格块会消失——需要重新应用。
