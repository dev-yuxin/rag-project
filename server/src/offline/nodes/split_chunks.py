import re
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from src.type import Chunk, OfflineState
from src.utils.md_utils import mask_code
from src.utils.node_utils import node_wrap


def split_by_title(md_path: Path, keep_orphan_title: bool = False) -> list[Chunk]:
    """按标题拆分"""
    content = md_path.read_text("utf-8")
    masked = mask_code(content)
    head_re = re.compile(r"^(#{1,6})([ \t].*)?$")
    chunks: list[Chunk] = []
    stack: list[tuple[int, str]] = []  # (层级, 标题行)
    cur_title = ""
    body: list[str] = []

    def flush():
        text = "\n".join(body).strip()
        if text or (cur_title and keep_orphan_title):
            chunks.append(
                Chunk(
                    cur_title=cur_title,
                    all_titles=[t for _, t in stack],
                    content=text,
                )
            )

    for orig, mask in zip(content.split("\n"), masked.split("\n")):
        line = mask.lstrip(" ")
        indent = len(mask) - len(line)
        m = head_re.match(line.rstrip()) if indent <= 3 else None
        # 掩码可能把行内代码变成空格伪造出标题空格（如 "#`x`"），用原文复核
        if m and head_re.match(orig.strip()):
            flush()
            level = len(m.group(1))
            while stack and stack[-1][0] >= level:
                stack.pop()
            cur_title = orig.strip()
            stack.append((level, cur_title))
            body = []
        else:
            body.append(orig)
    flush()
    return chunks


def split_by_size(
    chunks: list[Chunk], chunk_size=512, chunk_overlap=64, separators=None
) -> list[Chunk]:
    """再按递归字符切分（长切短合）"""
    if separators is None:
        separators = ["\n\n", "\n", "。", "！", "？", ". ", "! ", "? ", "，", ",", ""]
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=separators,
        # 保留块间空白，贪心合并用 "" 拼接才能无损还原原文
        strip_whitespace=False,
    )
    result: list[Chunk] = []
    for chunk in chunks:
        content = chunk["content"]
        if len(content) <= chunk_size:
            result.append(chunk)
            continue
        merged: list[str] = []
        buf = ""
        for piece in splitter.split_text(content):
            if buf and len(buf) + len(piece) > chunk_size:
                merged.append(buf)
                buf = piece
            else:
                buf += piece
        merged.append(buf)
        for text in merged:
            text = text.strip()
            if text:
                result.append(
                    Chunk(
                        cur_title=chunk["cur_title"],
                        all_titles=chunk["all_titles"],
                        content=text,
                    )
                )
    return result


@node_wrap("split_chunks")
def split_chunks(state: OfflineState) -> OfflineState:
    chunks = split_by_title(state["md_path"])
    chunks = split_by_size(chunks)
    for chunk in chunks:
        chunk["content"] = (chunk["cur_title"] + "\n\n" + chunk["content"]).strip()
    
    return {"chunks": chunks}
