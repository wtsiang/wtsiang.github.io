# -*- coding: utf-8 -*-
"""
根据仓库目录结构生成 docsify 的侧边栏 _sidebar.md 和顶部下拉 _navbar.md

docsify 规范要点（https://docsify.js.org/#/zh-cn/more-pages）：
  1. 链接路径必须用正斜杠 "/"，不能用 Windows 的反斜杠 "\\"。
  2. 首页链接用 "/" 才能在访问根地址时高亮。
  3. 只收录 .md 文件，其他格式（如 .mhtml）docsify 无法渲染，不列入目录。
  4. 路径保持中文原文即可——docsify 内部会对链接做 encodeURI，
     若在此处预先编码会被二次编码（%25）导致跳转 404。
  5. 顶部下拉只展示"分类"：每个含 md 的一级目录作为一个分组（当前为"学习"），
     其下每个含 md 的子目录作为一个分类项，链接指向该分类的第一篇笔记，
     保证点得开、不死链，且以后新增分类会自动同步。
"""

import os

# 自动取脚本所在目录作为要搜索、要生成的根目录（换盘/换机器都无需再改路径）
root_directory = os.path.dirname(os.path.abspath(__file__))
prefix_to_remove = root_directory + os.sep

# 要生成的目录文件，同样基于脚本所在目录
path_mulu_md = os.path.join(root_directory, "_sidebar.md")
path_navbar_md = os.path.join(root_directory, "_navbar.md")

# 不列出/不递归的目录
EXCLUDE_DIR = {
    ".git", "vx_attachments", "vx_images", "vx_recycle_bin",
    "vx_notebook", "vendor", "生活", "fonts", ".workbuddy",
}

# 不列出的文件（含脚本自身与站点配置）
EXCLUDE_FILE = {
    "vx.json", ".nojekyll", "index.html", "log.png", "favicon.png",
    "mulu.py", "update-deps.py", "README.md", "_coverpage.md",
    "_navbar.md", "_sidebar.md", "_404.md", "404.html", "versions.json",
    "更新记录.md",  # 已由 HEADER 固定入口列出，避免根目录扫描时重复
}

# 侧边栏顶部的固定入口（docsify 首页链接用 "/" 才会高亮）
HEADER = (
    "- [首页](/)\n"
    "- [更新记录](更新记录.md)\n"
    "\n"
)

# 顶部下拉的固定入口
NAVBAR_HEADER = (
    "- [首页](/)\n"
    "- [更新记录](更新记录.md)\n"
)


def url_path(rel_path):
    """把本地相对路径转成 docsify 可识别的 URL：仅把反斜杠换成正斜杠。
    保留中文原文，编码交给 docsify 内部的 encodeURI 处理。"""
    return rel_path.replace("\\", "/")


def display_name(filename):
    """链接显示文字去掉 .md 后缀，更清爽"""
    return filename[:-3] if filename.lower().endswith(".md") else filename


def sorted_entries(d):
    """返回 (子目录列表, md 文件列表)，各自排序，先目录后文件，与侧栏顺序一致"""
    try:
        entries = sorted(os.listdir(d))
    except OSError:
        return [], []
    dirs = [e for e in entries
            if os.path.isdir(os.path.join(d, e)) and e not in EXCLUDE_DIR]
    files = [e for e in entries
             if os.path.isfile(os.path.join(d, e))
             and e not in EXCLUDE_FILE
             and e.lower().endswith(".md")]
    return dirs, files


def generate_markdown_toc(root_dir, toc_list=None, level=0):
    if toc_list is None:
        toc_list = []

    indent = "  " * level  # docsify 用两个空格表示一级缩进
    dirs, files = sorted_entries(root_dir)

    for name in dirs:
        toc_list.append(f"{indent}- **{name}**\n")
        generate_markdown_toc(os.path.join(root_dir, name), toc_list, level + 1)

    for name in files:
        full_path = os.path.join(root_dir, name)
        rel = full_path.replace(prefix_to_remove, "")
        toc_list.append(f"{indent}- [{display_name(name)}]({url_path(rel)})\n")

    return toc_list


def first_md(d):
    """递归返回目录 d 下第一篇 md 的相对路径；顺序与侧栏一致（先子目录后文件）"""
    dirs, files = sorted_entries(d)
    for name in dirs:
        got = first_md(os.path.join(d, name))
        if got:
            return got
    if files:
        return url_path(os.path.join(d, files[0]).replace(prefix_to_remove, ""))
    return None


def generate_navbar(root_dir):
    """扫描含 md 的一级目录作为分组，其下含 md 的子目录作为分类下拉项"""
    lines = [NAVBAR_HEADER]
    groups = []
    for name in sorted(os.listdir(root_dir)):
        group_dir = os.path.join(root_dir, name)
        if not os.path.isdir(group_dir) or name in EXCLUDE_DIR:
            continue
        cats = []
        for sub in sorted(os.listdir(group_dir)):
            sub_dir = os.path.join(group_dir, sub)
            if (os.path.isdir(sub_dir) and sub not in EXCLUDE_DIR):
                target = first_md(sub_dir)
                if target:
                    cats.append((sub, target))
        if cats:
            groups.append((name, cats))

    for group_name, cats in groups:
        lines.append(f"- {group_name}\n")
        for cat_name, target in cats:
            lines.append(f"    - [{cat_name}]({target})\n")
    return lines


markdown_toc = generate_markdown_toc(root_directory)
with open(path_mulu_md, "w", encoding="utf-8") as fo:
    fo.write(HEADER + "".join(markdown_toc))
print(f"已生成 {path_mulu_md}，共 {len(markdown_toc)} 个条目")

navbar = generate_navbar(root_directory)
with open(path_navbar_md, "w", encoding="utf-8") as fo:
    fo.write("".join(navbar))
print(f"已生成 {path_navbar_md}，共 {len(navbar) - 2} 项（含分组标题）")
