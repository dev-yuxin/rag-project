import functools
import time

from src.type import NodeName, Step
from src.utils.logs_utils import log
from src.utils.task_utils import running_tasks


def node_start(task_id: str, node_name: NodeName):
    log(task_id, node_name, "start")
    running_tasks[task_id]["steps"].append(
        Step(node_name=node_name, start=int(time.time()), end=0, status=0, errors=[])
    )


def node_end(task_id: str, node_name: NodeName):
    log(task_id, node_name, "end")
    step = next(
        s
        for s in reversed(running_tasks[task_id]["steps"])
        if s["node_name"] == node_name
    )
    step["end"] = int(time.time())
    # 致命异常已由 record_node_error 置 -1，不覆盖；否则按有无 errors 推导
    if step["status"] != -1:
        step["status"] = 2 if step["errors"] else 1


def record_node_error(
    task_id: str,
    node_name: NodeName,
    error: BaseException,
    message: str = "",
    stop=False,
):
    step = next(
        s
        for s in reversed(running_tasks[task_id]["steps"])
        if s["node_name"] == node_name
    )
    step["errors"].append(message or repr(error))
    log(task_id, node_name, error, "error" if stop else "warning")
    if stop:
        step["status"] = -1
        running_tasks[task_id]["status"] = -1


def node_wrap(node_name: NodeName):
    """LangGraph 节点装饰器"""

    def decorator(func):
        @functools.wraps(func)
        def wrapper(state, *args, **kwargs):
            task_id = state["task_id"]
            node_start(task_id, node_name)
            try:
                result = func(state, *args, **kwargs)
            except Exception as error:
                record_node_error(task_id, node_name, error, stop=True)
                raise
            finally:
                node_end(task_id, node_name)
            return result

        return wrapper

    return decorator
