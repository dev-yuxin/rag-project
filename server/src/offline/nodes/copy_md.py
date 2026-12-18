import os
import shutil
from pathlib import Path

from dotenv import load_dotenv
from src.type import OfflineState
from src.utils.node_utils import node_wrap

load_dotenv(override=True)


@node_wrap("copy_md")
def copy_md(state: OfflineState) -> OfflineState:
    """txt/md 无需转换，原样复制到输出目录作为 md 处理"""
    origin_path = state["origin_path"]
    output_dir = Path(os.getenv("OUTPUT_DIR")) / origin_path.name
    md_path = output_dir / origin_path.name

    # 清空旧产物，避免同名文件残留
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True)
    shutil.copy2(origin_path, md_path)

    return {"md_path": md_path}
