import os
import shutil
import uuid
from pathlib import Path

from dotenv import load_dotenv
from fastapi import UploadFile
from src.offline.graph import get_graph
from src.storage.milvus import (
    chunk_collection_name,
    client,
    entity_collection_name,
    init_milvus,
)
from src.storage.minio import clear_bucket_prefix, init_bucket, upload_file_to_bucket
from src.utils.task_utils import (
    clear_task,
    filename_lock,
    running_tasks,
    save_task,
    task_collection,
    task_end,
    task_start,
)

load_dotenv(override=True)


class UploadService:
    def __init__(self):
        init_bucket()
        init_milvus()
        self.graph = get_graph()

    def upload_file(self, file: UploadFile) -> tuple[str, Path, str]:
        if not file.filename:
            raise ValueError("文件名不能为空")

        # 文件后缀名统一小写
        path = Path(file.filename)
        filename = path.with_suffix(path.suffix.lower()).name
        suffix = path.suffix.lower()
        if suffix not in {".txt", ".markdown", ".md", ".pdf", ".doc", ".docx"}:
            raise ValueError(
                "不支持的文件类型，仅支持 txt、md、markdown、pdf、doc、docx"
            )

        max_size = 10 * 1024 * 1024
        if (file.size or 0) > max_size:
            raise ValueError("文件大小超过限制")
        content = file.file.read(max_size + 1)
        if len(content) > max_size:
            raise ValueError("文件大小超过限制")

        # 校验真实文件类型：二进制格式比对魔数
        magic = {".pdf": b"%PDF-", ".doc": b"\xd0\xcf\x11\xe0", ".docx": b"PK\x03\x04"}
        if suffix in magic and not content.startswith(magic[suffix]):
            raise ValueError("文件内容异常，请确认文件未损坏")

        # 文本格式单独校验编码，必须是 UTF-8
        if suffix not in magic:
            try:
                content.decode("utf-8")
            except UnicodeDecodeError:
                raise ValueError("文件编码不是 UTF-8，请转换后重新上传") from None

        # 写文件前先注册任务占用文件名，同名重复上传在此被拒绝，
        # 避免覆盖运行中任务的源文件，也保证响应返回时任务已可查询
        task_id = str(uuid.uuid4())
        task_start(task_id, filename)

        # 写到 ORIGIN_DIR/filename/filename，同时上传到 minio prefix=filename
        try:
            origin_path = Path(os.getenv("ORIGIN_DIR")) / filename / filename
            origin_path.parent.mkdir(parents=True, exist_ok=True)
            origin_path.write_bytes(content)
            origin_url = upload_file_to_bucket(filename, origin_path)
        except Exception as error:
            clear_task(task_id)
            raise RuntimeError("文件导入失败") from error

        return task_id, origin_path, origin_url

    def has_file(self, filename: str) -> tuple[bool, bool]:
        # 落库文件名后缀统一小写，查询前先归一化
        path = Path(filename)
        filename = path.with_suffix(path.suffix.lower()).name
        is_running = any(
            t.get("filename") == filename and t["status"] == 0
            for t in list(running_tasks.values())
        )
        # 转义引号和反斜杠，防止用户输入改变 filter 表达式语义
        escaped = filename.replace("\\", "\\\\").replace('"', '\\"')
        is_existed = bool(
            client.query(
                entity_collection_name,
                filter=f'filename == "{escaped}"',
                output_fields=["filename"],
                limit=1,
            )
        )
        return is_running, is_existed

    def delete_file(self, filename: str):
        # 与 has_file 一致，查询前先归一化文件名
        path = Path(filename)
        filename = path.with_suffix(path.suffix.lower()).name
        # 全程持锁，与 task_start 注册互斥，防止删除期间同名文件并发上传
        with filename_lock:
            # 运行中任务（含已完成未落库）一律拒绝，不允许删除正在上传/处理的文件
            if any(
                t.get("filename") == filename for t in list(running_tasks.values())
            ):
                raise ValueError("文件正在处理中，请稍后再试")
            if not task_collection.count_documents(
                {"filename": filename, "task.deleted": {"$ne": True}}, limit=1
            ):
                raise ValueError("文件不存在")

            try:
                # 转义引号和反斜杠，防止用户输入改变 filter 表达式语义
                escaped = filename.replace("\\", "\\\\").replace('"', '\\"')
                client.delete(entity_collection_name, filter=f'filename == "{escaped}"')
                client.delete(
                    chunk_collection_name, filter=f'metadata["filename"] == "{escaped}"'
                )
                clear_bucket_prefix(filename)
                for dir_path in (
                    Path(os.getenv("ORIGIN_DIR")) / filename,
                    Path(os.getenv("OUTPUT_DIR")) / filename,
                ):
                    if dir_path.exists():
                        shutil.rmtree(dir_path)
                # 最后标记删除；中途失败时记录未标记，重试会重新执行（各步删除均幂等）
                task_collection.update_many(
                    {"filename": filename}, {"$set": {"task.deleted": True}}
                )
            except Exception as error:
                raise RuntimeError("文件删除失败，请重试") from error

    def run_offline_graph(self, task_id: str, origin_path: Path, origin_url: str):
        # 任务已在 upload_file 中注册，这里只负责执行与收尾
        input_state = {
            "task_id": task_id,
            "origin_path": origin_path,
            "origin_url": origin_url,
        }
        try:
            self.graph.invoke(input_state)
        finally:
            task_end(task_id)
            task = running_tasks[task_id]
            # 先落库再移出 running_tasks：删除接口拒绝任何在跑的同名任务，
            # 保证 save_task 不会与 delete_file 的标记删除交错
            save_task(task)
            clear_task(task_id)
