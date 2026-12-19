from pathlib import Path
from typing import Literal, NotRequired, TypedDict


class MdImg(TypedDict):
    start: int
    end: int
    pre_text: str
    next_text: str
    src: str
    alt: str


class MdTable(TypedDict):
    start: int
    end: int
    pre_text: str
    next_text: str
    desc: str


class Chunk(TypedDict):
    cur_title: str  # 当前标题（含 #）
    all_titles: list[str]  # 所有标题（含 #）
    content: str  # 正文（含当前标题）


class OfflineState(TypedDict, total=False):
    task_id: str
    origin_path: Path
    origin_url: str
    md_path: Path
    entity_name: str
    chunks: list[Chunk]


type NodeName = Literal[
    "to_md",
    "copy_md",
    "md_img",
    "md_table",
    "split_chunks",
    "recognize_entity",
    "embed_and_save",
]

# -1 致命异常失败，0 执行中，1 成功，2 基本成功但发生小异常
type Status = Literal[-1, 0, 1, 2]


class Step(TypedDict):
    node_name: NodeName
    start: float
    end: float  # 结束时间戳 0 表示还未结束
    status: Status
    errors: list[str]


class Task(TypedDict):
    task_id: str
    filename: NotRequired[str]  # 仅 offline 任务有
    status: Status
    steps: list[Step]
    deleted: NotRequired[bool]  # 文件已删除标记
