# -*- coding: utf-8 -*-
import os

# 自动取脚本所在目录作为要搜索、要生成的根目录（换盘/换机器都无需再改路径）
root_directory = os.path.dirname(os.path.abspath(__file__))
prefix_to_remove = root_directory + os.sep

# 要生成的目录文件，同样基于脚本所在目录
path_mulu_md = os.path.join(root_directory, "_sidebar.md")

# 用python根据文件路径生成markdown 目录
def generate_markdown_toc(root_dir, prefix_to_remove, toc_list=None, level=0):
    if toc_list is None:
        toc_list = []
    
    indent = '  ' * level  # 缩进
    # 去掉不需要列出的目录和文件
    exclude_dir  = [".git","vx_attachments","vx_images","vx_recycle_bin","vx_notebook","生活"]
    exclude_file = ["vx.json",".nojekyll","index.html","log.png","mulu.py","README.md","_coverpage.md","_navbar.md","_sidebar.md"] 

    for filename in os.listdir(root_dir):
        if filename in exclude_dir  or filename in exclude_file :
            continue
        # print(f"filename:{filename}")
        path = os.path.join(root_dir, filename)
        # print(f"path:{path}")
        if os.path.isdir(path):
            # 如果是目录，则递归调用，并增加缩进级别
            toc_list.append(f"{indent}- **{filename}**\n")
            generate_markdown_toc(path, prefix_to_remove, toc_list, level + 1)
        else:
            # 如果是文件，则添加到列表中
            path = path.replace(prefix_to_remove,'')
            toc_list.append(f"{indent}- [{filename}]({path})\n")
    
    return toc_list


# 生成Markdown目录列表
markdown_toc = generate_markdown_toc(root_directory,prefix_to_remove)

# 打印Markdown目录
# print("".join(markdown_toc))
with open(path_mulu_md,'w',encoding='utf-8') as fo:
    fo.write("".join(markdown_toc))