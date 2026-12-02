"""全局路径与平台常量。

所有落点集中在此，其他模块不得硬编码路径。
数据目录可通过环境变量 PERSONA_HUB_HOME 覆盖（用于隔离测试）。
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

APP_NAME = "persona-hub"
APP_NAME_CN = "人格中枢"

# 内核不再是独立软件，产品只有一个版本号：桌面外壳启动内核时用
# PERSONA_APP_VERSION 把 app.getVersion() 传进来，界面/接口自报的版本就是
# 这一份。没有外壳（源码直跑、单测、沙盒）时用下面的常量。
#
# 这个常量**必须与 desktop/package.json 的 version 同值**——verify-all 第 2 组
# 有一条「内核回落版本与桌面版本一致」的判据盯着它。别再加第二个「内核版本」
# 字段：两个版本号正是「装的是这一版、盘上是另一版」这种分裂的来源。
VERSION = os.environ.get("PERSONA_APP_VERSION", "").strip() or "0.3.20"

# ---------------------------------------------------------------- 安装根目录
# 两种运行形态要分开处理，否则打包后必然出问题：
#
#   源码运行：资源与数据都在项目目录
#   PyInstaller 单文件：资源被解压到临时目录 sys._MEIPASS（每次启动都可能变），
#                       而 exe 在 sys.executable 旁边 —— 用户数据必须落在 exe 边上，
#                       放临时目录里等于每次启动都清零。
#
# 所以拆成两个根：RESOURCE_ROOT 只读（找 web/ 与 personas/），ROOT 可写（放 data/）。
if getattr(sys, "frozen", False):
    ROOT = Path(sys.executable).resolve().parent
    RESOURCE_ROOT = Path(getattr(sys, "_MEIPASS", ROOT))
else:
    ROOT = Path(__file__).resolve().parent.parent
    RESOURCE_ROOT = ROOT

# 内置人格模板目录（随程序分发，只读）
PERSONAS_DIR = RESOURCE_ROOT / "personas"
# 前端静态资源
WEB_DIR = RESOURCE_ROOT / "web"


def data_root() -> Path:
    """运行时数据目录。

    优先级：PERSONA_HUB_HOME > <root>/data
    隔离测试时把 PERSONA_HUB_HOME 指向沙盒即可，绝不污染真实 vault。
    """
    env = os.environ.get("PERSONA_HUB_HOME")
    p = Path(env) if env else (ROOT / "data")
    p.mkdir(parents=True, exist_ok=True)
    return p


def vault_dir() -> Path:
    p = data_root() / "vault"
    p.mkdir(parents=True, exist_ok=True)
    return p


def log_path() -> Path:
    return data_root() / "hub.log"


def state_path() -> Path:
    return data_root() / "state.json"


# ---------------------------------------------------------------- 用户主目录
HOME = Path(os.path.expanduser("~"))
LOCALAPPDATA = Path(os.environ.get("LOCALAPPDATA", HOME / "AppData" / "Local"))
APPDATA = Path(os.environ.get("APPDATA", HOME / "AppData" / "Roaming"))


# 提示词的读取时机**按通道不同**，不能统一说「要重启」：
# 实测 USER.md 是每轮重读的（见 core/server.py 的 LIVE_CHANNELS），
# 其余通道没有实测数据。这里只负责「谁在跑」，不替业务下结论。
_HOST_PROC = {
    "WorkBuddy": ("workbuddy.exe",),
    "DSH": ("deepseek harness.exe", "dsh.exe"),
}


def host_processes() -> dict[str, int]:
    """正在运行的目标客户端，返回 {名称: 进程数}（只含命中的）。

    用途：判断"改动可能看不到"的风险，以及给用户一句可执行的兜底建议。
    **不要**据此直接断言"必须重启"——各通道读取时机不同，实测见 LIVE_CHANNELS。
    """
    import subprocess

    try:
        r = subprocess.run(
            ["tasklist", "/FO", "CSV", "/NH"],
            capture_output=True,
            timeout=8,
        )
        # 中文 Windows 的 tasklist 输出是 GBK，不是 UTF-8
        text = r.stdout.decode("gbk", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return {}

    names = []
    for line in text.splitlines():
        if line.strip():
            names.append(line.split(",")[0].strip('"').lower())

    out: dict[str, int] = {}
    for label, pats in _HOST_PROC.items():
        n = sum(1 for x in names if any(p in x for p in pats))
        if n:
            out[label] = n
    return out


def _chrome_candidates() -> list[Path]:
    pf = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    pf86 = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
    return [
        pf / "Google/Chrome/Application/chrome.exe",
        pf86 / "Google/Chrome/Application/chrome.exe",
        LOCALAPPDATA / "Google/Chrome/Application/chrome.exe",
    ]


def _edge_candidates() -> list[Path]:
    pf = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    pf86 = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
    return [
        pf86 / "Microsoft/Edge/Application/msedge.exe",
        pf / "Microsoft/Edge/Application/msedge.exe",
        LOCALAPPDATA / "Microsoft/Edge/Application/msedge.exe",
    ]


def browser_exe() -> tuple[Path, str] | None:
    """定位用哪个浏览器当窗口外壳，返回 (路径, 显示名)；都没有则 None。

    为什么优先 Chrome 而不是 Edge（2026-10-30 用户要求，方案 A）：
    Edge 是"系统自带、省事"的选择，但它的进程名、任务栏分组、右键菜单都更像浏览器，
    用起来不像一个独立软件。Chrome 的 `--app` 只是同一套机制换成用户更常用的浏览器，
    零依赖、零体积代价。Edge 保留为兜底：Chrome 没装的机器照样能跑。

    `--app` 的关键权限在于：没有地址栏、没有标签页、独立窗口尺寸，
    关掉窗口就等于退出程序——这些 Chrome 和 Edge 完全一致。
    """
    for c in _chrome_candidates():
        if c.is_file():
            return c, "Chrome"
    for c in _edge_candidates():
        if c.is_file():
            return c, "Edge"
    return None


# ---------------------------------------------------------------- 宿主安装目录
# 补宿主模板（让专家会话也读 SOUL.md）要写 `resources/app.asar.unpacked`，
# 所以必须知道 WorkBuddy 装在哪。装的位置并不固定：本机在 [REDACTED-HOST-INSTALL]，
# 别的机器可能在 Program Files 或 LocalAppData\Programs。
#
# 判定标志只看一个：`resources/app.asar.unpacked/resources/templates` 存不存在。
# 目录在就说明这是宿主安装根，别拿 exe 名字猜。
_HOST_CACHE: dict[str, Path | None] = {}


def _versioned_roots(base: Path) -> list[Path]:
    """WorkBuddy 5.12 起把应用体挪进 `versions/<版本>/`，安装根下只剩更新器。

    2026-12-02 实测：`[REDACTED-HOST-INSTALL]` 已不存在，
    模板落在 `versions/5.12.2/resources/app.asar.unpacked/resources/templates`。
    这是随版本号变的路径，写死任何具体版本号都会在下次更新后失效，
    所以按版本号倒序枚举，由 `host_install_dir()` 挑第一个真正含 templates 的。
    """
    try:
        dirs = [d for d in (base / "versions").iterdir() if d.is_dir()]
    except OSError:
        return []

    def _key(p: Path) -> list[int]:
        out: list[int] = []
        for seg in re.split(r"[.\-+]", p.name):
            try:
                out.append(int(seg))
            except ValueError:
                out.append(-1)
        return out

    dirs.sort(key=_key, reverse=True)
    return dirs


_REG_BASES: list[Path] | None = None


def _reg_str(key, name: str) -> str:
    try:
        import winreg

        v = winreg.QueryValueEx(key, name)[0]
        return v if isinstance(v, str) else ""
    except (OSError, ImportError):
        return ""


def _registry_bases() -> list[Path]:
    """从 Windows 卸载登记里读 WorkBuddy 的安装基目录。

    2026-12-02 实测：`InstallLocation` 是空的，但 `DisplayIcon` 一定有值
    （`[REDACTED-HOST-INSTALL]`）。所以两个字段都读，
    取到的目录再交给 `_versioned_roots()` 往下找 versions。

    这条路是唯一能自动跟随"装到哪个盘"的来源：写死盘符只在当前这台机器上有效，
    换机器、换目录、重装到别的盘都会失效——而失效的表现就是"找不到模板"。
    结果缓存：候选表每次状态检查都会重建，注册表遍历不值得反复跑。
    """
    global _REG_BASES
    if _REG_BASES is not None:
        return _REG_BASES
    _REG_BASES = []
    if os.name != "nt":
        return _REG_BASES
    try:
        import winreg
    except ImportError:
        return _REG_BASES

    hives = (
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
    )
    found: list[Path] = []
    for hive, sub in hives:
        try:
            parent = winreg.OpenKey(hive, sub)
        except OSError:
            continue
        try:
            total = winreg.QueryInfoKey(parent)[0]
        except OSError:
            total = 0
        for i in range(total):
            try:
                with winreg.OpenKey(parent, winreg.EnumKey(parent, i)) as k:
                    if "workbuddy" not in _reg_str(k, "DisplayName").lower():
                        continue
                    for field in ("InstallLocation", "DisplayIcon"):
                        raw = _reg_str(k, field)
                        if not raw:
                            continue
                        p = Path(raw.split(",")[0].strip().strip('"'))
                        if p.suffix.lower() == ".exe":
                            p = p.parent
                        if p.is_dir() and p not in found:
                            found.append(p)
            except OSError:
                continue
        try:
            winreg.CloseKey(parent)
        except OSError:
            pass
    _REG_BASES = found
    return found


def _disk_bases() -> list[Path]:
    """注册表一条都没登记时，按常见布局猜（绿色版、便携装、手工解压）。

    只在注册表没命中时才调用：扫盘比读注册表贵，不放主路径上。
    """
    out: list[Path] = []
    for letter in "CDEFG":
        root = Path(f"{letter}:/")
        try:
            if not root.is_dir():
                continue
        except OSError:
            continue
        for sub in ("", "tencent/", "app/tencent/", "Programs/", "Program Files/"):
            p = root / sub / "WorkBuddy" if sub else root / "WorkBuddy"
            try:
                if p.is_dir():
                    out.append(p)
            except OSError:
                continue
    return out


def host_candidates() -> list[Path]:
    """宿主安装基目录候选，按可信度排序。

    1. 环境变量 —— 测试与手动指定，优先级最高（沙盒隔离靠它）
    2. 手填提示文件 —— 用户兜底，不用改代码
    3. 注册表 —— 自动跟随实际安装位置，换盘换机都成立
    4. 系统默认安装位置 —— 常规安装
    5. 扫盘 —— 注册表没登记的绿色版
    """
    bases: list[Path] = []
    env = os.environ.get("WORKBUDDY_INSTALL_DIR")
    if env:
        bases.append(Path(env))
    hint = data_root() / "host-install-dir.txt"
    try:
        if hint.is_file():
            line = hint.read_text(encoding="utf-8").strip().splitlines()
            if line and line[0].strip():
                bases.append(Path(line[0].strip()))
    except OSError:
        pass
    bases += _registry_bases()
    bases += [
        LOCALAPPDATA / "Programs" / "WorkBuddy",
        Path(os.environ.get("ProgramFiles", r"C:/Program Files")) / "WorkBuddy",
        Path(os.environ.get("ProgramFiles(x86)", r"C:/Program Files (x86)")) / "WorkBuddy",
        Path(r"[REDACTED-HOST-INSTALL]"),
    ]
    if not any(_is_host_root(b) for b in bases):
        bases += _disk_bases()

    # 每个基目录既要试它本身（旧版把 resources 直接放在根下），
    # 也要试它下面 versions/<ver>/（新版，可能并存多个版本）。
    # 环境变量与手填提示必须走同一条展开，否则沙盒隔离会失效：
    # 只试基目录本身时，测试用的临时 host 会被跳过，直接回落到真实安装目录。
    out: list[Path] = []
    for b in bases:
        out.append(b)
        out.extend(_versioned_roots(b))
    # 注册表往往同时给出 InstallLocation 与 DisplayIcon，指向同一个目录；
    # 硬编码候选也可能与它重合。去重保序，省掉重复 stat。
    return list(dict.fromkeys(out))


def host_install_dir() -> Path:
    """WorkBuddy 安装根（含 resources/app.asar.unpacked 的那一层）。找不到时返回候选里第一个（不存在），调用方按 absent 处理。

    缓存结果：这个函数会被状态检查、补丁、预检反复调用，
    每次都去 stat 一堆路径在慢盘上肉眼可见地卡。

    但缓存必须能被宿主更新打破：宿主换版本目录（`versions/5.12.2` → `versions/5.13.0`）
    后，旧缓存指向已删目录，后续所有模板动作都会失败。所以命中缓存先验一次
    templates 是否还在，不在就整表重探。
    """
    key = "host"
    cached = _HOST_CACHE.get(key)
    if cached is not None and _is_host_root(cached):
        return cached
    for c in host_candidates():
        if _is_host_root(c):
            _HOST_CACHE[key] = c
            return c
    _HOST_CACHE[key] = None
    return host_candidates()[0]


def _is_host_root(p: Path) -> bool:
    try:
        return (p / "resources" / "app.asar.unpacked" / "resources" / "templates").is_dir()
    except OSError:
        return False


# 公开别名：状态检查要能区分"宿主找不到"和"模板被覆盖"——这两种故障的表现一样，
# 处理方式完全不同，报错文案必须分开。
is_host_root = _is_host_root
