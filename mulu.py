# -*- coding: utf-8 -*-
"""
根据仓库目录结构生成 docsify 侧边栏 _sidebar.md

docsify 规范要点（https://docsify.js.org/#/zh-cn/more-pages）：
  1. 链接路径必须用正斜杠 "/"，不能用 Windows 的反斜杠 "\\"。
  2. 首页链接用 "/" 才能在访问根地址时高亮。
  3. 只收录 .md 文件，其他格式（如 .mhtml）docsify 无法渲染，不列入目录。
  4. 路径保持中文原文即可——docsify 内部会对链接做 encodeURI，
     若在此处预先编码会被二次编码（%25）导致跳转 404。
"""

import os

# 自动取脚本所在目录作为要搜索、要生成的根目录（换盘/换机器都无需再改路径）
root_directory = os.path.dirname(os.path.abspath(__file__))
prefix_to_remove = root_directory + os.sep

# 要生成的目录文件，同样基于脚本所在目录
path_mulu_md = os.path.join(root_directory, "_sidebar.md")

# 不列出/不递归的目录
EXCLUDE_DIR = {
    ".git", "vx_attachments", "vx_images", "vx_recycle_bin",
    "vx_notebook", "vendor", "生活", "fonts",
}

# 不列出的文件（含脚本自身与站点配置）
EXCLUDE_FILE = {
    "vx.json", ".nojekyll", "index.html", "log.png", "favicon.png",
    "mulu.py", "update-deps.py", "README.md", "_coverpage.md",
    "_navbar.md", "_sidebar.md", "404.html", "versions.json",
}

# 侧边栏顶部的固定入口（docsify 首页链接用 "/" 才会高亮）
HEADER = (
    "- [首页](/)\n"
    "- [更新记录](更新记录.md)\n"
    "\n"
)


def url_path(rel_path):
    """把本地相对路径转成 docsify 可识别的 URL：仅把反斜杠换成正斜杠。
    保留中文原文，编码交给 docsify 内部的 encodeURI 处理。"""
    return rel_path.replace("\\", "/")


def display_name(filename):
    """链接显示文字去掉 .md 后缀，更清爽"""
    return filename[:-3] if filename.lower().endswith(".md") else filename


def generate_markdown_toc(root_dir, toc_list=None, level=0):
    if toc_list is None:
        toc_list = []

    indent = "  " * level  # docsify 用两个空格表示一级缩进

    # 先列目录，再列文件，并各自按名称排序，保证输出稳定
    try:
        entries = sorted(os.listdir(root_dir))
    except OSError:
        return toc_list

    dirs = [e for e in entries
            if os.path.isdir(os.path.join(root_dir, e)) and e not in EXCLUDE_DIR]
    files = [e for e in entries
             if os.path.isfile(os.path.join(root_dir, e))
             and e not in EXCLUDE_FILE
             and e.lower().endswith(".md")]

    for name in dirs:
        toc_list.append(f"{indent}- **{name}**\n")
        generate_markdown_toc(os.path.join(root_dir, name), toc_list, level + 1)

    for name in files:
        full_path = os.path.join(root_dir, name)
        rel = full_path.replace(prefix_to_remove, "")
        toc_list.append(f"{indent}- [{display_name(name)}]({url_path(rel)})\n")

    return toc_list


markdown_toc = generate_markdown_toc(root_directory)

with open(path_mulu_md, "w", encoding="utf-8") as fo:
    fo.write(HEADER + "".join(markdown_toc))

print(f"已生成 {path_mulu_md}，共 {len(markdown_toc)} 个条目")
