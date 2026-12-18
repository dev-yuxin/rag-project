from datetime import datetime
from pathlib import Path
from typing import Literal


def log(
    task_id: str,
    node_name: str,
    error_or_message: str | BaseException,
    level: Literal["info", "debug", "warning", "error"] = "info",
):
    logs_dir = Path(__file__).resolve().parents[2] / "logs"
    logs_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    detail = (
        error_or_message
        if isinstance(error_or_message, str)
        else repr(error_or_message)
    )
    with (logs_dir / f"{task_id}.log").open("a", encoding="utf-8") as f:
        f.write(f"{timestamp} {node_name} {level}: {detail}\n")
