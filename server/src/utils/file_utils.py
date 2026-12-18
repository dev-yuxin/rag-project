from pathlib import Path

from PIL import Image


def validate_img(file_path: Path, max_size=10):
    if not file_path.is_file():
        raise FileNotFoundError(f"{file_path} 文件不存在")
    size = file_path.stat().st_size
    if size > max_size * 1024 * 1024:
        raise ValueError(f"{file_path} 文件大小超过 {max_size} MB")
    try:
        with Image.open(file_path) as img:
            img.load()
    except Exception:  # noqa: BLE001
        raise ValueError(f"{file_path} 无效的图片")
