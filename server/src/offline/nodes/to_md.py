import os
import shutil
from pathlib import Path

from docvortex.export import materialize_middle, validate_materialized_assets
from dotenv import load_dotenv
from mineru import ParseResult, parse
from src.type import OfflineState
from src.utils.node_utils import node_wrap

load_dotenv(override=True)


def mineru_parse(origin_path: Path) -> Path:
    output_dir = Path(os.getenv("OUTPUT_DIR")) / origin_path.name
    md_path = output_dir / f"{origin_path.stem}.md"

    result = parse(origin_path, tier="standard")

    # 图片外置为 images/ 素材，所有产物基于同一份物化副本，md 内用相对路径引用
    middle, assets = materialize_middle(result.middle_json)
    validate_materialized_assets(middle, assets)
    exported = ParseResult(middle_json=middle)

    # 清空旧产物，避免同名文件残留
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True)

    md_path.write_text(exported.markdown(), encoding="utf-8")
    for path, payload in assets.items():
        target = output_dir / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)

    return md_path


@node_wrap("to_md")
def to_md(state: OfflineState) -> OfflineState:
    md_path = mineru_parse(state["md_path"])
    return {"md_path": md_path}


if __name__ == "__main__":
    mineru_parse(Path(r"F:\rag-project\server\origin\hak180产品安全手册.pdf"))
