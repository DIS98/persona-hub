# 人格中枢 · 桌面版（persona-desktop）

> 最后更新：2026-10-30 ｜ 阶段：开发 ｜ 版本：0.2.0 ｜ 下一步：安装包装一次实测

自带渲染引擎的独立窗口。**不依赖系统里装没装 Chrome / Edge** —— 这是它存在的唯一理由。

## 为什么另起一个项目

旧版（`[REDACTED-PROJECT-DIR]\`）的窗口是借系统浏览器的 `--app` 模式开的：
机器上没装 Chrome 也没有 Edge，就打不开。这个项目把外壳换成 Electron 自带的 Chromium，
装完即用。

**目录关系（2026-12-02 起：内核已整合进本软件）**：

| | 位置 | 作用 |
|---|---|---|
| 内核源码（唯一真源） | `[REDACTED-PROJECT-DIR]\` | `core/` + `hub.py`，398 项功能用例 + 13 项变异用例都在那边 |
| 外壳（本项目，产品唯一入口） | `[REDACTED-PROJECT-DIR]\desktop\` | 只做三件事：起内核、开窗口、退出时收干净 |

**内核不再是另一个软件**：它没有独立版本号、没有自己的更新通道，安装目录里也看不到它。

| 项 | 做法 |
|---|---|
| 存放 | 构建产物放 `desktop/kernel/persona-hub.exe`，由 `npm run fetch-kernel` 从内核项目取；打包时进 `app.asar`（`files: ["kernel/**/*"]`），**不再用 extraResources 在安装目录里单独放一个 exe** |
| 启动 | `src/main.js` 的 `kernelPath()` 把它按产品版本解到 `%APPDATA%\人格中枢桌面版\runtime\` 再 spawn；版本没变就直接复用缓存 |
| 版本 | 外壳把自己的 `app.getVersion()` 用 `PERSONA_APP_VERSION` 传给内核，界面/接口只有一个版本号 |
| 更新 | 只有整包安装一条路（`src/updater.js`）；内核不能单独升级，`/api/update/*` 已返回 404 `UPDATE_MOVED` |

**本项目里没有内核源码副本。** 只取**已构建产物**（按修改时间取最新一份），
复制一份源码会立刻产生两份会漂移的真源。

## 和旧版的三条隔离

用户明确要求「别影响现在这个程序的运行」，所以：

| 隔离项 | 做法 |
|---|---|
| **数据目录** | 后端用 `PERSONA_HUB_HOME` 指到 `%APPDATA%\人格中枢桌面版\data`，不碰旧项目的 `data\` |
| **端口** | 每次启动现挑一个空闲端口，不占旧版默认的 8799 |
| **进程** | 后端以 `--no-gui` 启动，**不触发**旧版的单实例守卫去复用别的实例 |

## 怎么跑

```bash
npm install
npm run fetch-kernel      # 从 ../.build/dist（最新构建）取内核 exe
npm start
```

`fetch-kernel` 也可以指定别的位置：

```bash
PERSONA_BACKEND_SRC=[REDACTED-LOCAL-PATH] npm run fetch-kernel
```

开发态 `npm start` 直接跑 `desktop/kernel/persona-hub.exe`，不解包；
只有打包后的程序才会往 `%APPDATA%\人格中枢桌面版\runtime\` 解一份。

## 怎么打包

**正式出包只走一条命令**（2026-12-03 起）：

```bash
npm run release
```

它按固定顺序做完五件事，任何一步失败都直接退出（顺序不能换）：

```
fetch-kernel → electron-builder --win nsis → 自签 → 按 sha256 前 8 位改名 → 写 site/ 的清单与页面
```

为什么写死：签名会改文件内容，**先按哈希改名再签名，名字里的哈希立刻作废**；反过来
"忘了 fetch-kernel"会让包里还是上一版内核（踩过：装的 1.14.16、盘上 1.14.18）。
脚本末尾会自核"页面版本号 == package.json 版本"，并对旧包给出提醒。

调试用：

```bash
npm run pack      # 只出免安装目录 release/win-unpacked/，不签名、不写 site/
npm run dist      # 只构建 + 打包，不签名、不改名、不写清单
```

产物（0.3.20 实测）：

| 文件 | 体积 | 实测 |
|---|---|---|
| `release\persona-desktop-0.3.20-13bb7505-setup.exe` | 116,581,504 B | ✅ 静默装 + 启动 + 卸载全过（内核自动解到 `userData\runtime\`，`v0.3.20`） |
| `release\win-unpacked\` | 目录 | ✅ 直接跑 `人格中枢桌面版.exe`，调试用（出包后建议删掉，占 400 MB） |

### 为什么只出安装包

| 形态 | 结论 |
|---|---|
| `zip` 绿色版 | 155 MB，**超过分享站单文件上限**（实测 118.7 MB 可传、155 MB 返回 403）→ 曾拆两卷分发，用户要解压两份到同一目录，容易缺文件 |
| `portable` 单文件 | 双击 5 秒内退出码 0，无窗口无后端（换 ASCII 路径复测同样失败）→ 弃用 |
| `nsis` 单击安装包 | 118.7 MB（LZMA 压缩，比 zip 小 36 MB）→ **当前唯一对外形态** |

### 安装行为（0.2.3 实测记录）

```
双击 setup → 无向导，直接装
安装位置  %LOCALAPPDATA%\Programs\persona-desktop\      367 MB，无需管理员权限
快捷方式  桌面 + 开始菜单「人格中枢桌面版」
注册项    HKCU\...\Uninstall\「人格中枢桌面版 0.2.3」
装完行为  自动启动（runAfterFinish），后端 v1.12.1 起来，hub.log 有启动记录
用户数据  %APPDATA%\人格中枢桌面版\data\  与安装目录分离，卸载不动
```

**配置要点**：`oneClick: true` + `perMachine: false`。
之前的向导式（`oneClick: false`）在本机**静默装不上**：`/S` 跑 3 分钟、目标目录 0 文件、进程挂在 GUI。
单击安装没有向导页，装没装是确定的，所以换成它。

### 卸载未完全验证（诚实记录）

`Uninstall 人格中枢桌面版.exe /currentuser /S` 跑完后**目录原样 367 MB、19 个文件都在**——
静默参数没生效（和装的时候同一类问题）。用户从「设置 → 应用」点卸载走 GUI，应该正常，但**我没验证过**。
这次的清理是手工做的：删目录 + 两个快捷方式 + HKCU 卸载项。


## 在线更新

标题栏右侧有「更新」按钮。一次点击 = 查一次；有新版时再点一次 = 下载 + 校验 + 安装。

```
检查   GET desktop-version.json?sharecode=…   → {latest, url, sha256, size, notes}
下载   GET url?sharecode=…                    → 边写边算 sha256
校验   大小必须相等 && sha256 必须相等，否则删文件并报错，绝不运行
安装   退出程序 → 安装包 /S 静默装（不弹向导、不自动启动）→ 用户从快捷方式打开
```

### 为什么不用 electron-updater

分享站对匿名请求返回 **403**，必须带 `?sharecode=…`；而 electron-updater 的 generic
provider 只会拼 `url + 文件名`，加不了查询参数。所以更新器是自己写的（`src/updater.js`），
契约只有三样：一个 JSON、一个 exe、一个 sha256。

更新源与内核「检查更新」是**两个文件**：`desktop-version.json`（外壳）与 `version.json`（内核）。
混用一个会让桌面版去下内核源码包——这正是上一版那个坏按钮干的事。

### 实测记录（0.3.0）

```
检查      当前 0.2.9 → 源上 0.3.0 有新版=true     ✅
下载      115,915,495 B，20.6 秒，大小与 sha256 均一致   ✅
篡改后     sha256 不符 → 抛错并删掉临时文件（未运行）    ✅
静默安装   setup.exe /S → 19 个文件 319 MB，不弹窗、不自动启动、不残留进程 ✅
整链演练   未做：需要两个版本（0.3.0 → 0.3.1）才能验证"旧版升到新版"，
           本轮已验的是三段各自的真行为
```

抓到的两个真 bug（都是实测才暴露的）：

| 症状 | 根因 |
|---|---|
| 检查能过、下载 403 | `download()` 拿的是更新源里的原始地址，没拼 `sharecode` |
| 下载"成功"但文件 0 字节 | `res.on('data')` 里只累加了计数与哈希，**漏了 `out.write(c)`**，于是大小与 sha256 全部"通过"，磁盘上是空文件 |

第二条尤其要记：**判据全绿、产物为空**。只看"校验通过"的日志永远发现不了。

### 调试钩子

```
PH_AUTOUPDATE_TEST=1     窗口就绪后自动检查（并把结果打进控制台）
PH_AUTOUPDATE_INSTALL=1  连下载和安装一起跑（跳过确认框）
```

只在开发与自动化里用，未设变量时完全不走。

## 外壳：看起来是个桌面软件

0.2.0 起窗口不再是"网页套壳"，做了这几件事：

| 部件 | 做法 |
|---|---|
| 标题栏 | 自绘 34px，左边应用名 + 右边功能图标与版本号；右上角最小化/最大化/关闭用 **Windows 原生**（`titleBarOverlay`），不自己画 |
| 侧栏 | 原来的横向 tab 挪进页面**本来就有**的左侧栏，成为竖向导航；选中项左侧一条竖条 |
| 托盘 | 托盘图标 + 右键菜单（显示主界面 / 打开数据目录 / 退出）；双击托盘恢复窗口 |
| 关窗行为 | 关窗口 = 收到托盘，不退出。真退出走托盘菜单里的「退出」 |
| 窗口位置 | 记在 `userData\window.json`，下次按原位原尺寸打开 |
| 滚动条 | 换成细条，贴近桌面软件观感 |

### 实现方式：注入，不改后端界面

页面那套 HTML/CSS 旧版（浏览器壳）也在用。直接改会连带改变旧版的样子，
所以这里用 `webContents.insertCSS` + `executeJavaScript` 在**本外壳的窗口内**改造：

1. 造标题栏，把 `.topbar-right` 那几个图标挪进去
2. 把 `.tabs` 挪进 `.side .side-scroll` 顶部，变成竖向导航
3. 删掉 `.topbar`（名字已经在标题栏里）

### 走错的一版（值得记）

第一版把 `.topbar` **整条**转成竖栏，结果出现两个侧栏：页面里 `main > .side` 本来就有一个，
两个侧栏互挤，右侧内容被压到只剩一个字宽，出现**竖排文字**。

正确做法是"把导航并进已有的侧栏"，不是"再造一个侧栏"。
判断依据：改布局前先看页面原有的骨架，别只看自己要改的那一块。

### 调试用截图

外壳的样子没法靠日志确认，只能真截一张看：

```bash
set ELECTRON_RUN_AS_NODE= && set PH_SHOT=[REDACTED-LOCAL-PATH] && npx electron .
```

设了 `PH_SHOT` 会：等 2.5 秒 → 截图 → 退出。**默认不跳过首次引导**——
以前反过来设了就 `?noguide=1`，结果「引导到底弹没弹」永远截不到。要截主界面就显式设
`PH_SHOT_NOGUIDE=1`。
不设这个变量就不会走。实测打包版与开发版截图的 sha256 完全一致，说明打包没有改变渲染。


## 首次启动会搬一次人格库

桌面版用独立数据目录，旧版里那些人**不会自动出现**。所以首次启动做一次性搬迁：

```
[迁移] 已从旧版复制 11 个人格：[REDACTED-PROJECT-DIR]//data//personas
       -> [REDACTED-LOCAL-PATH]
```

三条约束：

| 约束 | 为什么 |
|---|---|
| 只搬 `personas/`，不搬 `vault/`、快照 | 快照是旧版的运行时状态，搬过来只会混乱 |
| 只在目标为空时搬 | 绝不覆盖你在桌面版里新建的东西 |
| 源目录只读 | 旧版一行不改 |

可用 `PERSONA_LEGACY_DATA` 指定旧的 data 目录。搬完就不再执行（目标非空即跳过）。

## 验证：一个脚本跑完，连跑三遍

`persona-hub/tools/verify-all.py` 是跨两个项目的全链路检查，分五组：

| 组 | 查什么 |
|---|---|
| 1 | **完整性守护**：真实 `USER.md` 的 sha256 前后必须逐字节一致 |
| 2 | 静态：语法、版本真源、图标存在 |
| 3 | 真实数据只读：自检 / 破甲度 / 云记忆 / 预算 / 人格正文 |
| 4 | 沙盒写路径演练：并存不覆盖旧人格 → 替换只留一份 → 快照可还原 |
| 5 | 全套单元与集成测试（8 个 suite） |

```bash
python tools/verify-all.py            # 全部五组
python tools/verify-all.py --pass 4    # 只跑写路径演练
```

**为什么要写它**：`tests/` 覆盖不到"真实数据只读"和"写路径演练"这两段；
而且需要一个能反复跑、结果可比的口子——用户明确要求"开发完多验证几次"。

## 这轮验证抓出来的两个真 bug

### ① 打包后托盘图标是空的

```
[托盘] 找不到图标： ...\resources\app.asar\build\icon.png
```

`build/` 属于 electron-builder 的 **buildResources**，不会被打进 asar。
运行时按 `__dirname/../build` 找必然失败——开发时能跑，打包后托盘就没图标。

修法：图标写进 `extraResources`，路径统一走 `assetPath()`（打包后取 `process.resourcesPath`，开发时取 `build/`）。
验证：`[托盘] 图标 ...resources\icon.png 读取结果=正常 尺寸={"width":256,"height":256}`

### ② 桌面版看不到旧版的人格

不是 bug 而是隔离的代价，但用户最在意的恰恰是这些人格，所以补了一次性迁移（见上一节）。

## 外壳行为的实测记录

| 行为 | 实测 |
|---|---|
| 单实例 | 第二次启动后 electron 仍 4 个、后端仍 2 个（只唤醒已有窗口） |
| 退出清理 | 正常退出后 electron=0、后端=0，日志 `[退出] 按端口清掉了 1 个后端监听进程` |
| 窗口记忆 | `window.json` = `{"x":320,"y":76,"width":1280,"height":880}` |
| 托盘 | 打包后图标读出 256×256，非空 |
| 数据隔离 | 桌面版写 `%APPDATA%\人格中枢桌面版\data`，旧版 `data\` 未变 |

## 三个踩过的坑

**1. `ELECTRON_RUN_AS_NODE=1`**

从另一个 Electron 应用（某些 IDE、终端封装、包括本机的 WorkBuddy 面板）里启动时，
环境里会带着这个变量，`electron.exe` 会退化成一个纯 Node 进程：
`require('electron')` 拿到的是路径字符串，`app` 是 `undefined`，报错是
`Cannot read properties of undefined (reading 'requestSingleInstanceLock')`。

主进程开头加了一条明确的检查，报错时会直接点出这个变量；
手动启动时清掉即可：`set ELECTRON_RUN_AS_NODE= && npm start`。

**2. 孤儿后端（已修两次）**

后端是 PyInstaller 单文件，本身是「启动器 + 工作进程」两级结构：
我们 spawn 到的是启动器，真正监听端口的是它的子进程。

第一版清理逻辑只记了启动器的 pid，强杀 Electron 之后**工作进程仍然活着并占着端口**，
下次启动就会变成两个后端各跑各的（实测残留两条）。
现在改成：把 `{pid, port}` 写进 `userData\backend.json`，下次启动先 `ping` 确认那个端口上
确实是本程序，再用 `netstat -ano` 找到真正监听它的进程杀掉。**先 ping 再杀**是安全前提——
端口会被系统回收再分配给别人，盲杀等于杀掉无关进程。

## 目录

```
persona-desktop/
├─ src/main.js              主进程：单实例、挑端口、起内核、开窗口、退出清理
├─ scripts/fetch-kernel.mjs 取内核产物（按修改时间取最新一份）
├─ build/icon.ico           应用图标（取自内核项目的图标，保持同一套视觉）
├─ kernel/                  内核 exe（构建产物，打包进 app.asar，安装目录里看不到）
└─ release/                 打包输出
```

## 已知未做

- **孤儿后端**：Electron 被强杀（任务管理器结束进程）时后端可能残留。
  启动时会按 `userData\backend.pid` 清理上一次的残留；被强杀那一次仍需手动确认。
- **自动更新**：没做。旧版是靠替换 exe 实现的。

## 吸收了上一个桌面项目的三条经验

参考 `[REDACTED-WORKSPACE]`（ClashDeck）：

1. **安装包单形态**：`electron-builder` 只出 `nsis`（`oneClick: true`）。绿色版与 portable 都因体积/可用性问题弃用，理由见「怎么打包」。
2. **单一版本真源**：版本只写 `package.json` 一处，`electron-builder` 从这里注入。
3. **开发源与运行实例分离**：本目录只放开发源，不往里写用户数据（数据在 `%APPDATA%`）。

那个项目还留了一条反向经验：它 v2.0 把「网页 + WebView2」改成了原生 WPF，
体积从 112MB 降到 69MB，理由是 **WebView2 不可靠、还要随包分发安装器**。
我们没法照抄（界面是 5000 多行 HTML/JS，重写成 WPF 不现实），
但它指出的问题正是这里要解决的——所以选 Electron（自带 Chromium），而不是 WebView2 方案。
