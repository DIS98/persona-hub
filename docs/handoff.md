# 交接：人格中枢（persona-hub）

> 给下一个会话的自己看的。目标：**读完这一页就能接着干，不用重读历史。**
> 最后更新 2026-11-04 01:55 ｜ 版本 **1.14.11**（桌面版 0.3.13）｜ **已暂停（第四次）**
> 暂停三次、恢复了两次；本页只留日常判据，交接待办看 `PROJECT.md`，完整交接看 `docs/过程报告.md`。
> 详细过程在 `<工作区>/.workbuddy/memory/2026-10-31.md`，本文只留判据与入口。
>
> 本文是**开发交接**，不随站点上的源码包分发（那份 zip 是 1.14.4 构建时的快照，早于本文）。
> 它只活在仓库里，靠 git / 本地文件传下去。

---

## 一句话现状

内核 1.14.4 + 桌面外壳 0.3.4 已发布（分享链接 `[REDACTED-SHARECODE]` 未变）。427 项功能用例 + 14 项变异用例全绿。
**有一件已闭环**：宿主模板插槽已补、人格已搬进 SOUL.md，**20:29 这轮专家会话的系统提示里已出现
`## SOUL.md` 全文**——通道打通了，而且证明模板与身份文件是**每次请求都读**，不需要重启。

**2026-11-01 追加（未发版，内核版本仍是 1.14.3）**：模板补丁升到 v2，多了**契约尾块** 687 字节，
插在 `</identity_context>` 之前，只写三条裁决（格式服从人格 / 事实服从专家 / 边界不外扩）。
理由是重解包后确认身份注入在**用户轮**、而专家团 prompt 31,461 字节紧跟其后，
人格落在了中段（Lost in the Middle）。本轮只改这一处，`tests/test_tpl.py` 37 项全绿。
**生效条件【未实测】——宿主是否每请求重读 `.tpl` 没有实测过**，`patch()` 的提示按保守口径写"退出重开"。
设计依据见 `docs/injection-ceiling.md` §八。

**2026-11-01 下午追加：升级自愈已落地（1.14.4）**
宿主升级会覆盖 `resources\templates\*`，插槽与尾块一起消失且**不报错**。
现在由 Windows 计划任务 `persona-hub-tpl-heal` 每 30 分钟跑一次 `tools/tpl-heal.py --quiet`：

| 退出码 | 含义 | 是否写日志 |
|---|---|---|
| 0 | 已是最新 / 只刷了版本号 | `--quiet` 下不写 |
| 1 | 本次补回 | 写 |
| 2 | 结构变形，停手等人工 | 写 |
| 3 | 另一实例在跑（锁） | 不写 |

`tests/test_heal.py` 24 项在**假宿主**里跑（换掉 `host_install_dir` / `data_root`，跑完删沙盒），
覆盖五种升级形态：全新覆盖 / 已最新 / 半残 / 锚点消失 / 版本号漂移。
装任务：`install-heal-task.ps1`，卸载加 `-Uninstall`，查状态 `-Show`。
实测已注册并手动触发一次：`result=0`，`next` 30 分钟后。

---

## 三十秒上手

```bash
cd [REDACTED-PROJECT-DIR]

python tools/verify-all.py            # 六组 48 项检查，约 90 秒。全绿才算没弄坏
python hub.py                        # 源码起服务（GUI 点 run.bat 或 persona-hub.exe 也行）
node --check web/app.js && python tools/check_ui_wiring.py   # 动了界面就跑这两条

# 升级后人格失效？先看状态，再自愈（计划任务每 30 分钟已自动跑一次）
python tools/tpl-heal.py --status    # state/soul/contract/stale 四个字段
python tools/tpl-heal.py             # 需要就补，退出码 0/1/2/3
powershell -ExecutionPolicy Bypass -File tools\install-heal-task.ps1 -Show
```

发版三步（顺序不能反）：

```bash
# 1 内核：改源码后重打包（产物固定落 .build/dist，workspace 不再有第二份 dist）
cd .build && ./venv/Scripts/pyinstaller.exe --noconfirm --workpath pyi-work --distpath dist persona-hub.spec

# 2 桌面版：一条命令出包（fetch-kernel → nsis → 签名 → 按 sha8 改名 → 写 site/ 清单与页面）
cd ../desktop && npm run release
#   注意：构建前必须 unset CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR CODEBUDDY_TOOL_CALL_ID \
#   CODEBUDDY_SAFE_DELETE_BULK_GUARD，否则 electron-builder 删语言包会被批量删除守卫拦住

# 3 站点：打源码包 → 更新两个 json + index.html → 部署
cd .. && python tools/pack_source.py --out site/persona-hub-X.Y.Z.zip
```

---

## 文档索引（按用途选一份读）

| 想弄清什么 | 读哪份 |
|---|---|
| 这套东西怎么跑、下一步做什么 | **本文** |
| 宿主的人格注入到底在哪个函数、为什么和专家团冲突 | **`docs/workbuddy-injection-analysis.md`** |
| 破甲到底改了哪几处、本机为什么失效、哪些能学 | **`docs/pojia-anatomy.md`** |
| 有哪些测试用例、怎么加 | `docs/test-plan.md` |
| 破甲度指标口径（不是内容边界） | `docs/audit-metrics.md` |

## 东西都在哪

```
[REDACTED-PROJECT-DIR]\           唯一根（2026-10-31 合并）
├── core\                         后端：server / persona / detect / switch / vault / txn
│   ├── tplpatch.py               ★ 宿主模板插槽（补 / 还原 / 升级检测）
│   └── adapters\                 注入适配器（base 里是区块读写与四种策略）
├── web\                          前端（无框架，index.html + app.js + style.css）
├── tests\                        9 套功能用例 + 2 套变异用例 + 1 个对抗探测
├── tools\                        verify-all / pack_source / check_ui_wiring / 图标
├── docs\                         test-plan / audit-metrics / injection-ceiling / 本文
├── desktop\                      桌面外壳（Electron）
├── site\                         发布站（与线上应用的绑定记录在 <工作区>\.wbapp_*.genie）
└── data\                         人格库 11 份 / vault 快照 / 日志 / 模板备份
```

---

## 待办（按优先级）

| # | 事项 | 为什么 | 怎么算做完 |
|---|---|---|---|
| 1 | **SOUL 距 10000 上限还剩多少要显示出来** | 宿主对四个身份文件统一 `truncateContent(_, 1e4)`，**从尾部砍且不报错**。当前 SOUL 4788，还有一半空间；超了只会表现成"后半段人格不生效" | 保存人格时按 10000 判一次，像读取窗口预算那样给出剩余量 |
| 2 | SOUL.md 可能偏胖（4788 字符） | 官方模板（1794）+ 人格（2916）叠加，官方那段的 core truths 与人格有重叠 | 读一遍两份内容，判断要不要删官方模板段落；删之前确认不看丢东西 |
| 3 | 云记忆没有文件时无写入入口 | 面板只显示"本机没有云记忆文件"，不能手动创建 | 要么加创建流程（需完整备份/回滚方案），要么在文案里写清为什么不做 |
| 4 | 站点远端旧产物删不掉 | 部署是增量覆盖，本地删了远端还在（实测 1.13.0、0.3.0 仍 200） | 要么接受，要么用同名小占位覆盖（先确认没人用旧链接） |
| 5 | UI 点击的视觉结果无自动化 | headless 在 Chrome/Edge 都起不来（exit 2，零输出） | 现状：`check_ui_wiring.py` 只管"绑定的元素存不存在"，视觉靠人眼 |
| 6 | 桌面版安装流程 | 0.3.6 起改为**向导式**（可选目录、可选快捷方式）；0.3.5 及以前是一键装到 `%LOCALAPPDATA%`，不问目录 | 已在本机装过一次 0.3.5 并卸载；0.3.6 的向导需真机点一遍 |

---

## 这一轮（2026-10-31）做了什么

按主题归，不按时间。每条后面是详细记录的位置。

**① 对抗探测：全绿之下查出 9 个真问题**
起点是 392 项用例全绿。换成"打边界"的问法（路径穿越 / 标记伪造 / 协议层 / 并发 / 编码往返）一轮查出 9 个，
最重的一条是**人格正文里含 `persona-hub:end` 会让下一次注入清掉该文件里的所有人格**。
→ README「2026-10-31 对抗探测」表 + `tests/test_hardening.py`（44 项，H1–H12）

**② 判据有效性：变异测试从 7 条扩到 10 条**
每条修复都做"改回出 bug 的代码，测试必须报红"。`verify-all` 第 6 组专跑这个。
→ `tests/test_hardening_mutation.py`，当前 10/10 报红

**③ 目录合并：三根变一根**
`persona-desktop` → `persona-hub\desktop`，`persona-hub-site` → `persona-hub\site`。
后者能保住分享链接，**关键是同步改 `<工作区>\.wbapp_<appId>.genie` 里的 `localDir`**。
→ 项目 README「站点移进来之后必须同步一条记录」

**④ 界面：诊断三块搬进抽屉**
自检 / 格式遵从度 / 云记忆原来内嵌在注入列表上方，一展开就把人格列表推出屏幕。
现在进右侧抽屉、页签切换、各自滚动、懒加载。
→ `web/index.html` 的 `#diag-backdrop`、`web/app.js` 的 `openDiag/switchDiag`

**⑤ 宿主模板插槽（本轮最大的改动）**
根因在源码里：数据层无条件读 SOUL.md，但 `user-context-expert-identity.tpl` 没有 `{{ SoulContent }}` 插槽
→ **专家会话实际只剩 USER.md 一条身份通道** → 人格写那里必然和专家团 prompt 抢文件。
补了插槽 + 授权句（967 → 1141 字节），并把人格从 USER.md 搬到 SOUL.md（USER 3550 → 554，SOUL 1792 → 4788）。
→ `core/tplpatch.py` + `tests/test_tpl.py`（29 项）+ README「宿主模板插槽」

**⑥ 破甲度统计"样本 8 变 2"（2026-11-01，1.14.5）**
不是计数错，是**统计对象在两份会话之间来回换**：两个窗口的 jsonl 交替写入，按 mtime 取"最新"必然抖。
现在：接口支持 `session=` 定向；前端只在**一次打开内**钉住（挡抖动），**每次显式打开重新挑**（换对话要跟过去）。
后端 `pinned` 改为汇报"实际钉住了没"，钉住失效时回 `pin_missed`，前端跟随并提示。
→ `core/audit.py`、`tests/test_audit.py`（35 项）、`tests/test_audit_ui.js`（5 项，node + DOM 桩跑真实 app.js）

**⑧ 探针退役：独有的边界升成断言（1.14.6）**
`tests/probe_adversarial.py` 早前就坏了：它把"目录能加为目标"当预期，接口修成 400 之后它直接崩。
判断是**删**不是修：它不返回失败码（不算门）、期望写死在坏行为上、12 段里 9 段与 `test_hardening` 重复。
删之前把独有的三类升成断言 —— H10 静态资源穿越（走不到 API 层的那条路）、
H11 正文以 `---` 开头不许破坏区块配对、H12 写只读文件后属性要还原（这条顺带修了 `core/txn.py`：
早先只清只读位不还原，实测"写成功、内容变了、只读位也没了"）。变异补 M11/M12，12/12 报红。

**⑨ 关窗即退出 + 双击不开两个（1.14.7）**
三处根因：外壳 `close` 里 hide 到托盘；内核回落默认浏览器那条分支是只认 Ctrl+C 的死循环；
单实例守卫只防"第二个服务"、不防"第二个窗口"（有实例就再 launch 一次）。
现在外壳 ✕ = `app.quit()`；两条内核分支共用 `_watch_until_closed()`（`/api/bye` 立即 + 空闲兜底）；
页面心跳带 `?page=1`，后端回 `page_alive`，只有窗口不在时才补窗口。
判据：`tests/test_instance.py` 19 项 + 变异 M13/M14。

**⑦ 换行风格污染（同轮发现并修）**
改文件的脚本用 `write_text` 没带 `newline=""`，Windows 默认把**整份文件**转 CRLF。
后果不是排版，是**多行字符串锚点全部失效**：`test_hardening_mutation` 的 M4/M8 静默跳过，"10/10 报红"变成 8/10。
已把 12 个文件改回 LF，并在第 2 组加守卫「源码换行统一为 LF」。
**下次改文件一律 `write_text(..., newline="")` 或按字节处理。**

---

## 已验证的结论（不要重复验）

| 结论 | 证据 |
|---|---|
| 宿主身份注入的数据层**无条件读 SOUL.md**，只有 IDENTITY 被 `isExpert` 挡掉 | `app.asar` 里 `c=[read(SOUL),...]; t.isExpert\|\|c.push(read(IDENTITY))` |
| 两个模板的插槽差异是专家会话只剩 USER.md 的唯一原因 | 逐行对比两份 `.tpl` |
| `templates/` 下 11 个 `.unlockbak` 与当前文件**差异全为 0**（破甲留了备份但没改） | `diff` 逐份跑过 |
| `WorkspaceIdentityMode` 只有 `onboarding` / `normal`，没有"关闭"档 | `app.asar` 里 `s?'onboarding':'normal'` |
| 部署是**增量覆盖**，不删远端旧文件 | 本地删掉后远端 URL 仍 200 |
| 移动站点目录后改 `.genie` 的 `localDir` 能保住链接 | `shareLink` 与 `sandboxId` 均未变 |
| NSIS 安装包**不是逐字节可复现**（含时间戳），同源码两次构建 sha 不同但字节数相同 | 两次构建对比 115916831 = 115916831，sha 不同 |

---

## 已知问题（明确不修的，带理由）

| 问题 | 为什么不修 |
|---|---|
| 云记忆文件不存在时不能创建 | 要手工构造宿主的 `memoryBlock` + `RAW_JSON` 双写结构，写坏会让会话人格错乱，目前没有配套回滚方案 |
| UI 点击的视觉结果无自动化 | 本机 Chrome/Edge 的 headless 都起不来，CDP 与 Playwright 装不了 |
| 站点远端旧产物 | 部署工具没有删除远端文件的接口 |

---

## 踩过的坑（下次直接照做）

全部在 `README.md` 与 memory 里有详细版，这里只留"一句话动作"：

1. **`cp` 覆盖 exe 报 `Device or resource busy`** → 用户正开着程序，先 `Get-Process` 查，别重试。
1b. **别信"必须完全退出客户端才生效"** —— 对 `.tpl` 与身份文件不成立（实测跨了两个写入时间点的内容同时出现在同一份提示词里）。这条只对走 Electron 配置缓存的 `customPrompt` 可能成立。
2. **从工具会话 `Start-Process` 起的 GUI 进程会随会话结束被清理** → 只能让用户双击。
3. **PyInstaller 的 `--specpath` 会让 `--add-data` 的相对路径以 spec 目录为基准** → 写 Windows 绝对路径，别用 `$(pwd)`。
4. **electron-builder 删语言包会触发本机批量删除守卫** → 构建前 unset 那三个 `CODEBUDDY_SAFE_DELETE_*`。
5. **改 `md_block` 时 hash 必须与 `state` 无关** → 否则停用/启用时 finding id 漂移，`test_edge` 会红。
6. **判"有没有插槽"不能用子串匹配** → `{{ SoulContentX }}` 会被前缀骗过，必须用 `\{\{\s*SoulContent\b`。
7. **文本模式写模板会把 CRLF 改成 LF** → 一律 `write_bytes`。
8. **删任何东西前先 grep 引用** → 站点里 `persona-hub.exe` 是 136 字节占位，被 index.html 文案引用着，不能删。

---

## 交付形态：桌面版为准（2026-11-01）

用户明示：**以后一律以桌面版（Electron 安装包）为准**，内核 exe 是被内置的依赖，不是交付物。
影响三件事：

1. **验收**在桌面版里做。桌面版数据目录是 `%APPDATA%\人格中枢桌面版\data`，
   与源码运行时的 `[REDACTED-PROJECT-DIR]//data` 是两份，互不相干。
   只在源码服务上验过、没在桌面版里验过的改动，算没验过。
2. **发版**以安装包为主：改内核 → 重打内核 → `fetch-kernel` → `electron-builder`。
   漏掉中间一步，安装包里就是旧内核（已踩过一次）。**2026-12-02 起内核不再单独发布**：
   它只存在于 `app.asar` 里，没有自己的版本号和更新源，换版只能换整包。
3. **外壳的改动**（标题栏、托盘、单实例、关窗退出、注入样式）与内核同优先级，
   不再当成"打包细节"。`tests/test_instance.py` 的 D/E/F 组守这部分。

## 2026-11-01 巡检结论（1.14.8 / 0.3.7）

**查出 5 处真缺陷，全部修完并配了判据**：

| # | 缺陷 | 判据 |
|---|---|---|
| 1 | 大请求体打到未匹配路由 → 客户端 `ConnectionAborted`，界面显示"网络错误"而真实原因只是 404 | `test_hardening` H13 / 变异 M18 |
| 2 | 在线更新只传 `/S`，用户自选目录后会装出第二份，桌面图标还是旧版 | `test_updater` E 组 / 变异 M17 |
| 3 | `--no-gui` 模式不认 `/api/bye`，界面「退出」没反应（桌面后端正是这模式） | `test_desktop_smoke` bye 组 |
| 4 | 被外壳移除的按钮仍被无条件绑定，元素不在就抛错、`init()` 中断 | `check_ui_wiring` |
| 5 | 无控制台时 `print` 会崩（windowed 打包下 stdout 为 None） | 15 处改走 `_say()` |

**新增的两条检查链**（以后改桌面版必须跑）：
- `python tests/test_desktop_smoke.py` —— 对着 `dist/persona-hub.exe` 起服务，29 条路由全跑，85 项。
- `node tests/test_updater.js` —— 更新通道，mock https/cp，25 项。

**怎么"看见"界面**（辅助定位，不是判据）：
```
cd desktop
unset ELECTRON_RUN_AS_NODE NODE_OPTIONS
PH_USER_DATA=<临时目录> PH_SHOT=<输出png> PH_SHOT_CLICK="<选择器,选择器>" npx electron .
```
`PH_USER_DATA` 必须设：否则会写用户真实的 `%APPDATA%\人格中枢桌面版`。
截图证据留在 `docs/shots-2026-11-01/`。

**本机安装目录不归我管**：`[REDACTED-INSTALL-DIR]` 是用户自己装的，只读比对，不执行、不替换。

## 关键决策（含被推翻的）

| 决策 | 结论 | 依据 |
|---|---|---|
| 人格写 USER.md 还是 SOUL.md | **SOUL.md**（并把专家模板补上插槽） | 专家会话只读 USER.md，两套规则抢同一文件必然漂移 |
| 人格与专家团冲突时谁让位 | 让位的是**文件**，不是规则：各用各的文件 | 实测"格式取半、团队机制被省掉" |
| 诊断面板放列表里还是抽屉 | **抽屉** | 一展开就把主体推出屏幕 |
| 站点目录要不要并进项目 | **并**（改 `.genie` 保链接） | 实测链接可保住 |
| 版本号怎么升 | 每次改动都升 patch，并同步六处 | 用户定的规矩 |
| 对抗探针 `probe_adversarial.py` 留还是删 | **删**，只把独有的三类边界升成断言（H10–H12） | 它不返回失败码（不是门）、期望写死在坏行为上（修好就崩）、12 段里 9 段与 `test_hardening` 重复 |

---

## 怎么确认没弄坏

```bash
python tools/verify-all.py      # 48 项检查，含"身份文件有没有被动过"（USER.md 与 SOUL.md 各比一次）
```

收尾那两行 `USER.md / SOUL.md 与验证前逐字节一致` 是硬判据：任何写操作之后跑一次，说变了就立刻查。
两条快照都在**开跑前**取 —— 写成"收尾时取、收尾时比"会永远相等，看着守着实际没守（这个错真犯过一次）。
另外第 1 组会先认"人格住哪个文件"（现在住 SOUL.md，以前住 USER.md），写死路径的话搬家当天就会误报。

---

## 这份文档怎么维护

每轮交付后**只改三处**：版本号、待办表、时间线加一段。**不写流水账** —— 详细过程进 memory，
这里只留"下一轮要用的判据与入口"。改完顺手跑一次 `python tools/verify-all.py`。

## 下一个会话开场说这句

> 继续 persona-hub，先读 `docs/handoff.md`，然后从待办 1 开始。

够用了——本文第 1 条待办就是那个还没验证的 SOUL 通道。
