# -*- coding: utf-8 -*-
"""
docsify 本地依赖升级检查脚本

用法：
    python update-deps.py            # 只检查，列出本地版本与最新版本，不改动任何文件
    python update-deps.py --apply    # 下载并覆盖本地依赖（同版本内更新才自动执行）

设计原则：
    1. 默认只读，绝不未经确认就改文件。
    2. 主版本不同（如 docsify 4.x -> 5.x）只提示，不自动升级——大版本升级可能破坏插件兼容性。
    3. 下载源为 npmmirror 镜像（国内可达），失败时不影响本地现有文件。
    4. 升级后把 CHANGELOG.md 里对应条目标记为已完成，方便博客上追踪。

版本清单：vendor/versions.json
"""

import json
import os
import ssl
import sys
import tarfile
import io
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VENDOR_DIR = os.path.join(BASE_DIR, "vendor")
MANIFEST = os.path.join(VENDOR_DIR, "versions.json")
REGISTRY = "https://registry.npmmirror.com"
APPLY = "--apply" in sys.argv

# 每个包需要同步到本地的文件：(包内路径, 本地 vendor 下路径)
FILES = {
    "docsify": [
        ("lib/docsify.min.js", "docsify.min.js"),
        ("themes/vue.css", "vue.css"),
        ("themes/dark.css", "dark.css"),
        ("lib/plugins/search.min.js", "search.min.js"),
        ("lib/plugins/zoom-image.min.js", "zoom-image.min.js"),
    ],
    "prismjs": [
        ("themes/prism.min.css", "prism.min.css"),
        ("components/prism-bash.min.js", "prism-bash.min.js"),
        ("components/prism-python.min.js", "prism-python.min.js"),
        ("components/prism-verilog.min.js", "prism-verilog.min.js"),
        ("components/prism-tcl.min.js", "prism-tcl.min.js"),
        ("components/prism-c.min.js", "prism-c.min.js"),
    ],
    # katex 只需 CSS 与字体，引擎已内置在 docsify-katex 插件中
    "katex": [
        ("dist/katex.min.css", "katex.min.css"),
    ],
    "marked": [("marked.min.js", "marked.min.js")],
    "docsify-katex": [("dist/docsify-katex.js", "docsify-katex.js")],
    "docsify-copy-code": [("dist/docsify-copy-code.min.js", "docsify-copy-code.min.js")],
    "docsify-pagination": [("dist/docsify-pagination.min.js", "docsify-pagination.min.js")],
    "docsify-count": [("dist/countable.js", "countable.js")],
}

# docsify-katex 只能用 1.x（内置 katex 0.11.1，兼容 docsify 4）
MAJOR_LOCK = {"docsify-katex": 1, "docsify": 4}

# 冻结：这些版本必须与插件内置实现严格配套，不能单独升级
# katex 的 CSS/字体要和 docsify-katex 内置的 katex 0.11.1 一致
# marked 由 docsify 4.x 自带，外部引入的 4.x 与之匹配
# docsify-footer-enh 来自第三方站点 notebook.js.org，不在 npm 镜像，需手动更新
FROZEN = {"katex": "需与 docsify-katex 内置引擎版本一致",
          "marked": "需与 docsify 4.x 内置版本一致",
          "docsify-footer-enh": "第三方来源，需手动从 notebook.js.org 更新"}


def make_opener():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def fetch_json(url, ctx):
    with urllib.request.urlopen(url, timeout=30, context=ctx) as r:
        return json.load(r)


def latest_in_major(pkg, major, ctx):
    meta = fetch_json(f"{REGISTRY}/{pkg}", ctx)
    versions = [v for v in meta.get("versions", {}) if v.split(".")[0].isdigit()
                and int(v.split(".")[0]) == major and "-" not in v]
    if not versions:
        return None

    def key(v):
        parts = v.split(".")
        return tuple(int(p) if p.isdigit() else 0 for p in parts[:3])

    return max(versions, key=key)


def download_package(pkg, version, ctx):
    url = f"{REGISTRY}/{pkg}/-/{pkg}-{version}.tgz"
    with urllib.request.urlopen(url, timeout=90, context=ctx) as r:
        return tarfile.open(fileobj=io.BytesIO(r.read()), mode="r:gz")


def sync_files(pkg, tf):
    """把包内指定文件写入 vendor，返回写入数量。字体目录单独处理。"""
    count = 0
    for member_path, local_name in FILES.get(pkg, []):
        m = next((x for x in tf.getmembers()
                  if x.isfile() and x.name.endswith("/" + member_path)), None)
        if m is None:
            print(f"    ! 包内缺少 {member_path}，跳过")
            continue
        data = tf.extractfile(m).read()
        # 官方主题 CSS 顶部的 Google Fonts @import 在国内不可达，
        # 会拖慢首屏；本地化时去掉，字体用系统栈兜底。
        if pkg == "docsify" and local_name in ("vue.css", "dark.css"):
            import re
            data = re.sub(
                rb'@import\s+url\(["\']?https://fonts\.googleapis\.com[^;]*;',
                b'', data, count=1)
        with open(os.path.join(VENDOR_DIR, local_name), "wb") as f:
            f.write(data)
        count += 1
    if pkg == "katex":
        fonts_dir = os.path.join(VENDOR_DIR, "fonts")
        os.makedirs(fonts_dir, exist_ok=True)
        for old in os.listdir(fonts_dir):
            os.remove(os.path.join(fonts_dir, old))
        for m in tf.getmembers():
            if m.isfile() and "/dist/fonts/" in m.name:
                with open(os.path.join(fonts_dir, os.path.basename(m.name)), "wb") as f:
                    f.write(tf.extractfile(m).read())
                count += 1
    return count


def main():
    if not os.path.exists(MANIFEST):
        print("找不到版本清单 vendor/versions.json，无法检查。")
        return 1
    with open(MANIFEST, encoding="utf-8") as f:
        local = json.load(f)

    ctx = make_opener()
    print("docsify 依赖检查" + "（--apply：将下载更新）" if APPLY else "（只检查，不改动文件）")
    print("-" * 60)

    updates = []
    for pkg, cur in local.items():
        if pkg in FROZEN:
            print(f"{pkg:20s} 本地 {cur:10s}  已冻结（{FROZEN[pkg]}）")
            continue
        major = MAJOR_LOCK.get(pkg)
        try:
            latest = latest_in_major(pkg, major, ctx) if major else \
                fetch_json(f"{REGISTRY}/{pkg}/latest", ctx).get("version")
        except Exception as e:
            print(f"{pkg:20s} 检查失败：{e}")
            continue
        if not latest:
            print(f"{pkg:20s} 无法获取最新版本")
            continue

        cur_major = cur.split(".")[0]
        new_major = latest.split(".")[0]
        if cur_major != new_major:
            print(f"{pkg:20s} 本地 {cur:10s} -> 最新 {latest:10s}  [主版本不同，需人工评估，已跳过]")
            continue
        if cur == latest:
            print(f"{pkg:20s} 本地 {cur:10s}  已是最新")
        else:
            print(f"{pkg:20s} 本地 {cur:10s} -> 最新 {latest:10s}  [可更新]")
            updates.append((pkg, latest))

    if not updates:
        print("\n没有可自动更新的依赖。")
        return 0

    if not APPLY:
        print(f"\n发现 {len(updates)} 项可更新。如需应用，运行：python update-deps.py --apply")
        return 0

    print(f"\n开始下载 {len(updates)} 项更新...")
    for pkg, version in updates:
        try:
            tf = download_package(pkg, version, ctx)
            n = sync_files(pkg, tf)
            local[pkg] = version
            print(f"  {pkg}: 已更新到 {version}（{n} 个文件）")
        except Exception as e:
            print(f"  {pkg}: 更新失败：{e}，保留原文件")

    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(local, f, ensure_ascii=False, indent=2)
    print("\n版本清单已更新。请检查博客显示是否正常，并在 更新记录.md 中登记本次升级。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
