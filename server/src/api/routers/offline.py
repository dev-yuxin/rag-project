from functools import cache

from fastapi import APIRouter, BackgroundTasks, Depends, UploadFile
from pydantic import BaseModel, Field
from src.api.services.upload import UploadService
from src.type import Task
from src.utils import task_utils

router = APIRouter(prefix="/offline")


# 单例缓存业务处理层
@cache
def get_upload_service():
    return UploadService()


class HasFileResponse(BaseModel):
    success: bool = Field(default=True, description="接口是否成功")
    message: str = Field(default="", description="接口异常信息")
    is_running: bool | None = Field(default=None, description="文件是否正在处理")
    is_existed: bool | None = Field(default=None, description="文件是否已落库")


@router.post("/has_file", response_model=HasFileResponse)
def has_file(filename: str, service: UploadService = Depends(get_upload_service)):  # noqa: B008
    try:
        is_running, is_existed = service.has_file(filename)
        return HasFileResponse(is_running=is_running, is_existed=is_existed)
    except Exception as error:  # noqa: BLE001
        return HasFileResponse(success=False, message=str(error))


class UploadResponse(BaseModel):
    success: bool = Field(default=True, description="接口是否成功")
    message: str = Field(default="", description="接口异常信息")
    task_id: str | None = Field(default=None, description="任务id")


@router.post("/upload", response_model=UploadResponse)
def upload_file(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    service: UploadService = Depends(get_upload_service),  # noqa: B008
):
    try:
        task_id, origin_path, origin_url = service.upload_file(file)
        # 开启异步任务
        background_tasks.add_task(
            service.run_offline_graph, task_id, origin_path, origin_url
        )
        return UploadResponse(task_id=task_id)
    except Exception as error:  # noqa: BLE001
        return UploadResponse(success=False, message=str(error))


class TaskResponse(BaseModel):
    success: bool = Field(default=True, description="接口是否成功")
    message: str = Field(default="", description="接口异常信息")
    task: Task | None = Field(default=None, description="任务信息")


@router.get("/task/{task_id}", response_model=TaskResponse)
def get_task(task_id: str):
    try:
        task = task_utils.get_task(task_id)
        if task is None or task.get("deleted"):
            return TaskResponse(success=False, message="任务不存在")
        return TaskResponse(task=task)
    except Exception as error:  # noqa: BLE001
        return TaskResponse(success=False, message=str(error))


class TaskListResponse(BaseModel):
    success: bool = Field(default=True, description="接口是否成功")
    message: str = Field(default="", description="接口异常信息")
    task_list: list[Task] | None = Field(default=None, description="所有落库的任务信息")


@router.get("/task", response_model=TaskListResponse)
def get_all_tasks():
    try:
        # 按时间倒序，同 filename 只保留最新一条；无 filename 的任务不去重
        task_list = []
        seen_filenames = set()
        for doc in task_utils.task_collection.find(
            {"task.deleted": {"$ne": True}}
        ).sort("timestamp", -1):
            task = doc["task"]
            filename = task.get("filename")
            if filename is not None:
                if filename in seen_filenames:
                    continue
                seen_filenames.add(filename)
            task_list.append(task)
        return TaskListResponse(task_list=task_list)
    except Exception as error:  # noqa: BLE001
        return TaskListResponse(success=False, message=str(error))


class DeleteResponse(BaseModel):
    success: bool = Field(default=True, description="接口是否成功")
    message: str = Field(default="", description="接口异常信息")


@router.post("/delete", response_model=DeleteResponse)
def delete_by_filename(
    filename: str, service: UploadService = Depends(get_upload_service)  # noqa: B008
):
    try:
        service.delete_file(filename)
        return DeleteResponse()
    except Exception as error:  # noqa: BLE001
        return DeleteResponse(success=False, message=str(error))
