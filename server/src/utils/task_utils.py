import os
import threading
import time

from dotenv import load_dotenv
from src.storage.mongo import mongodb
from src.type import Task

load_dotenv(override=True)

running_tasks: dict[str, Task] = {}

_lock = threading.Lock()

# 文件名注册与删除互斥：delete_file 全程持有，task_start 注册时持有
filename_lock = threading.Lock()


def task_start(task_id: str, filename: str | None = None):
    # 与 delete_file 互斥：要么注册在先（删除被拒），要么删除完成后再上传
    with filename_lock, _lock:
        # 仅 offline 任务（有 filename）做同名去重
        if filename is not None and any(
            t.get("filename") == filename and t["status"] == 0
            for t in running_tasks.values()
        ):
            raise RuntimeError(f"文件 {filename} 正在处理中")
        task = Task(task_id=task_id, status=0, steps=[])
        if filename is not None:
            task["filename"] = filename
        running_tasks[task_id] = task


def task_end(task_id: str):
    with _lock:
        task = running_tasks[task_id]
        statuses = {s["status"] for s in task["steps"]}
        # 未执行任何节点（兜底，正常由 API 层校验）、有致命异常或未正常结束的节点 => 异常；
        # 否则有非阻塞异常 => 基本成功；否则成功
        if not task["steps"] or -1 in statuses or 0 in statuses:
            task["status"] = -1
        elif 2 in statuses:
            task["status"] = 2
        else:
            task["status"] = 1
        # 状态置为非 0 即释放文件名，允许同名新任务；task 记录留待 clear_task 清理


def clear_task(task_id: str):
    with _lock:
        running_tasks.pop(task_id, None)


# MongoDB 库/集合在首次写入时惰性创建，无需初始化
task_collection = mongodb[os.getenv("MONGO_TASK_COLLECTION", "task")]


def save_task(task: Task):
    doc = {
        "timestamp": int(time.time()),
        "task": task,
    }
    if "filename" in task:
        doc["filename"] = task["filename"]
    # 保留已有的删除标记，避免整文档替换时把 task.deleted 覆盖掉
    old = task_collection.find_one({"_id": task["task_id"]}, {"task.deleted": 1})
    if old and old.get("task", {}).get("deleted"):
        task["deleted"] = True
    task_collection.replace_one({"_id": task["task_id"]}, doc, upsert=True)


def get_task(task_id: str) -> Task | None:
    task = running_tasks.get(task_id)
    if task:
        return task
    doc = task_collection.find_one({"_id": task_id})
    return doc["task"] if doc else None
