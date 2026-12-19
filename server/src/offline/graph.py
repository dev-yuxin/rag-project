from pathlib import Path

from langgraph.graph import END, START, StateGraph
from src.offline.nodes.copy_md import copy_md
from src.offline.nodes.embed_and_save import embed_and_save
from src.offline.nodes.md_img import md_img
from src.offline.nodes.md_table import md_table
from src.offline.nodes.recognize_entity import recognize_entity
from src.offline.nodes.split_chunks import split_chunks
from src.offline.nodes.to_md import to_md
from src.storage.milvus import init_milvus
from src.storage.minio import init_bucket
from src.type import OfflineState
from src.utils.task_utils import (
    clear_task,
    running_tasks,
    save_task,
    task_end,
    task_start,
)


def start_router(state: OfflineState):
    """按文件后缀决定后续流程"""
    suffix = state.get("origin_path").suffix
    if suffix in [".txt", ".md", ".markdown"]:
        return "copy_md"
    elif suffix in [".pdf", ".doc", ".docx"]:
        return "to_md"
    else:
        return END


def get_graph():
    builder = StateGraph(state_schema=OfflineState)

    builder.add_node(to_md)
    builder.add_node(copy_md)
    builder.add_node(md_img)
    builder.add_node(md_table)
    builder.add_node(recognize_entity)
    builder.add_node(split_chunks)
    builder.add_node(embed_and_save)

    builder.add_conditional_edges(START, start_router)
    builder.add_edge("to_md", "md_img")
    builder.add_edge("copy_md", "md_img")
    builder.add_edge("md_img", "md_table")
    builder.add_edge("md_table", "recognize_entity")
    builder.add_edge("recognize_entity", "split_chunks")
    builder.add_edge("split_chunks", "embed_and_save")
    builder.add_edge("embed_and_save", END)

    graph = builder.compile()

    return graph


if __name__ == "__main__":
    init_bucket()
    init_milvus()

    graph = get_graph()
    origin_path = Path(r"F:\rag-project\server\origin\hak180产品安全手册.pdf")
    task_id = "123"

    task_start(task_id, origin_path.name)
    try:
        state = graph.invoke(
            input={
                "task_id": task_id,
                "origin_path": origin_path,
                "origin_url": ""
            }
        )
    finally:
        task_end(task_id)
        task = running_tasks[task_id]
        clear_task(task_id)
        save_task(task)
