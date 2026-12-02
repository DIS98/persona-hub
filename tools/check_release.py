#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发布后核对：线上分享页是否已经和本地 site/ 是同一份。

为什么单列一个脚本：部署是**增量覆盖**、没有回滚接口，而"部署成功"这句话
在客户端看来只有一个判据——按 desktop-version.json 指过去的那个地址，
下载回来逐字节等于本地刚出的包。缺任何一环，用户点「更新」都会失败，
而失败长得像网络问题。

四条判据：
  1. 清单可读、latest 与本地 site/desktop-version.json 一致
  2. 清单里的包地址 HTTP 200，Content-Length 与清单 size 一致
  3. 把包整个下载下来，sha256 与清单 sha256 一致（核心，前两条都可能假通过）
  4. 介绍页上的版本号与下载按钮指向本版（页面没更新 = 新用户下到旧包）

用法：
    python tools/check_release.py             # 只比对，不落盘（约 110 MB 流量）
    python tools/check_release.py --page      # 顺带核对页面版本号
    python tools/check_release.py --local     # 只核本地，不联网（部署前自检）
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
HOST = "https://persona-hub.example.invalid"

PASS = 0
FAIL = 0
FAILS: list[str] = []


def check(name: str, ok: bool, detail: object = "") -> bool:
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"  OK   {name}")
    else:
        FAIL += 1
        FAILS.append(name)
        print(f"  FAIL {name}  -> {detail}")
    return ok


def fetch(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "persona-hub-release-check"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", action="store_true", help="同时核对介绍页上的版本号")
    ap.add_argument("--local", action="store_true", help="只核本地 site/，不联网")
    args = ap.parse_args()

    feed_path = SITE / "desktop-version.json"
    if not check("site/desktop-version.json 存在", feed_path.is_file(), feed_path):
        return 1
    feed = json.loads(feed_path.read_text(encoding="utf-8"))
    ver = str(feed.get("latest") or "")
    url = str(feed.get("url") or "")
    sha = str(feed.get("sha256") or "")
    size = int(feed.get("size") or 0)
    print(f"  清单：latest={ver} size={size} sha256={sha[:16]}…")

    pkg_path = SITE / f"persona-desktop-{ver}-{sha[:8]}-setup.exe"
    if check("清单文件名与 sha8 对得上", url.endswith(pkg_path.name + "?sharecode=[REDACTED-SHARECODE]")
             or pkg_path.name in url, url):
        pass
    local = pkg_path
    if check("本地站点目录有这一版安装包", local.is_file(), local):
        got = hashlib.sha256(local.read_bytes()).hexdigest()
        check("本地包 sha256 与清单一致", got == sha, f"{got} vs {sha}")
        check("本地包体积与清单一致", local.stat().st_size == size,
              f"{local.stat().st_size} vs {size}")

    if args.local:
        return report()

    # ---- 线上
    try:
        raw = fetch(f"{HOST}/desktop-version.json?sharecode=[REDACTED-SHARECODE]")
    except urllib.error.HTTPError as exc:
        check("线上清单可读（带 sharecode，匿名 403 是预期）", False, f"HTTP {exc.code}")
        return report()
    except OSError as exc:
        check("线上清单可读", False, exc)
        return report()

    try:
        live = json.loads(raw.decode("utf-8"))
    except ValueError:
        check("线上清单是合法 JSON", False, raw[:120])
        return report()
    check("线上 latest 与本地一致", live.get("latest") == ver,
          f"线上 {live.get('latest')} vs 本地 {ver}")
    check("线上 sha256 与本地一致", live.get("sha256") == sha,
          f"线上 {str(live.get('sha256'))[:16]}… vs {sha[:16]}…")

    live_url = str(live.get("url") or "")
    try:
        req = urllib.request.Request(live_url, method="HEAD",
                                     headers={"User-Agent": "persona-hub-release-check"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            clen = int(resp.headers.get("Content-Length") or 0)
        check("线上包 HEAD 200 且长度一致", clen == size, f"线上 {clen} vs 清单 {size}")
    except urllib.error.HTTPError as exc:
        check("线上包可访问", False, f"HTTP {exc.code}（404 = 部署没带上这个文件）")
        return report()
    except OSError as exc:
        check("线上包可访问", False, exc)
        return report()

    # 核心判据：整包下载后比哈希。前面的长度/清单都可能"看着对"。
    print("  正在下载线上包比哈希（约 110 MB，慢一点是正常的）…")
    try:
        blob = fetch(live_url, timeout=300)
    except OSError as exc:
        check("线上包可下载", False, exc)
        return report()
    got = hashlib.sha256(blob).hexdigest()
    check("线上包与清单逐字节一致", got == sha, f"下载 {got[:16]}… vs 清单 {sha[:16]}…")

    if args.page:
        try:
            html = fetch(f"{HOST}/?sharecode=[REDACTED-SHARECODE]").decode("utf-8", "replace")
        except OSError as exc:
            check("介绍页可读", False, exc)
            return report()
        check("介绍页版本号已更新", bool(re.search(rf'class="ver">桌面版 v{re.escape(ver)}', html)),
              "页面顶栏还是旧版本号")
        check("介绍页下载按钮指向本版",
              pkg_path.name in html or f"v{ver}" in html, "页面链接是旧包")

    return report()


def report() -> int:
    print(f"\n通过 {PASS} 项，失败 {FAIL} 项")
    if FAILS:
        print("失败项：")
        for f in FAILS:
            print(f"  - {f}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
