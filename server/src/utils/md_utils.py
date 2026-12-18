import re
from pathlib import Path

from src.type import MdImg, MdTable


def mask_code(content: str) -> str:
    """将围栏代码块（```/~~~，含未闭合）掩码为等长空白，保留换行，偏移不变。

    闭合围栏须以与开头完全相同的围栏串起始，其后可追加任意个 ` 或 ~（允许混合）；
    匹配不到闭合时视为未闭合，掩码至文件末尾。
    """
    fence_re = re.compile(
        r"^(`{3,}|~{3,}).*?(?:^\1[`~]*\s*$|\Z)", re.MULTILINE | re.DOTALL
    )
    return fence_re.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), content)


def extract_images(md_path: Path, max_length=100) -> tuple[str, list[MdImg]]:
    """抽取 Markdown 图片，返回 (原文本, 图片信息列表)。

    start/end 为原文字符偏移，后续可按偏移直接替换（从后往前替换可保持偏移有效）；
    pre_text/next_text 为原文中匹配位置前/后最多 max_length 个字符。

    支持：
    - 标准语法 ![alt](src)，含空 alt、带 title 的 ![alt](src "title")（src 只取 url，丢弃 title）
    - url 含一层成对括号（如 xxx(1).jpg、xxx (1).jpg）
    - src/alt 做 strip()
    - 围栏代码块（```/~~~，含未闭合）内的图片不抽取（见 mask_code）

    不支持的罕见情形：
    - 引用式 ![alt][ref]、HTML <img> 标签
    - alt 含嵌套方括号、url 含不成对/多层括号、括号外空格、尖括号包裹
    - 行内代码 span（`![](x)`）及缩进代码块中的图片
    """
    img_re = re.compile(
        r"!\[(?P<alt>[^\]]*)\]\(\s*(?P<src>(?:[^()\s]|\s*\([^()]*\))+)(?:\s[^)]*)?\)"
    )
    content = md_path.read_text(encoding="utf-8")
    imgs = [
        MdImg(
            start=m.start(),
            end=m.end(),
            pre_text=content[max(0, m.start() - max_length) : m.start()],
            next_text=content[m.end() : m.end() + max_length],
            src=m.group("src").strip(),
            alt=m.group("alt").strip(),
        )
        for m in img_re.finditer(mask_code(content))
    ]
    return content, imgs


def extract_tables(md_path: Path, max_length=100) -> tuple[str, list[MdTable]]:
    """抽取 Markdown 表格，返回 (原文本, 表格信息列表)，desc 置 "" 待后续填充。

    start/end 为原文字符偏移，后续可按偏移直接替换（从后往前替换可保持偏移有效）；
    pre_text/next_text 为原文中匹配位置前/后最多 max_length 个字符。

    支持：
    - GFM 管道表：连续 2 行以上以 | 开头的行块
    - HTML <table>...</table>（MinerU 复杂表格输出，忽略大小写）
    - 围栏代码块（```/~~~，含未闭合）内的表格不抽取（见 mask_code）

    不支持的罕见情形：
    - 嵌套表格（非贪婪匹配到第一个 </table>）
    - 省略行首 | 的管道表
    - 行内代码 span 及缩进代码块中的表格语法
    - HTML 表与管道表匹配区间重叠（HTML 表内出现行首 | 的行），重叠时按偏移替换会互相破坏
    """
    table_res = (
        re.compile(
            r"<table\b.*?</table>", re.IGNORECASE | re.DOTALL
        ),  # 复杂表格（HTML）
        re.compile(r"(?:^\|.*$\n?){2,}", re.MULTILINE),  # 简单表格（GFM 管道表）
    )
    content = md_path.read_text(encoding="utf-8")
    masked = mask_code(content)
    matches = sorted(
        (m for r in table_res for m in r.finditer(masked)),
        key=lambda m: m.start(),
    )
    tables = [
        MdTable(
            start=m.start(),
            end=m.end(),
            pre_text=content[max(0, m.start() - max_length) : m.start()],
            next_text=content[m.end() : m.end() + max_length],
            desc="",
        )
        for m in matches
    ]
    return content, tables


def replace_images(content: str, imgs: list[MdImg]) -> str:
    for img in sorted(imgs, key=lambda x: x["start"], reverse=True):
        # alt 或 src 为空则删除整张图片
        replacement = f"![{img['alt']}]({img['src']})" if img["alt"] and img["src"] else ""
        content = content[: img["start"]] + replacement + content[img["end"] :]
    return content


def replace_tables(content: str, tables: list[MdTable]) -> str:
    for t in sorted(tables, key=lambda x: x["start"], reverse=True):
        pre = content[: t["start"]].rstrip("\n")
        nxt = content[t["end"] :].lstrip("\n")
        content = (
            (pre + "\n\n" if pre else "")
            + t["desc"]
            + ("\n\n" + nxt if nxt else "")
        )
    return content
