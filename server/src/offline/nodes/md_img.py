import base64
import mimetypes
import re
import uuid
from pathlib import Path

import requests
from langchain_core.messages import HumanMessage
from langchain_core.messages.content import create_image_block, create_text_block
from PIL import Image
from pydantic import BaseModel, Field
from src.storage.minio import clear_bucket_prefix, upload_file_to_bucket
from src.type import MdImg, OfflineState
from src.utils.llm_utils import get_prompt, vlm
from src.utils.md_utils import extract_images, replace_images
from src.utils.node_utils import node_wrap, record_node_error


def validate_img(file_path: Path, max_size=10) -> str:
    """校验图片，一次打开同时返回小写格式名；不符合预期抛异常，由节点层补原始 src 后统一记录"""
    if not file_path.is_file():
        raise FileNotFoundError("文件不存在")
    if file_path.stat().st_size > max_size * 1024 * 1024:
        raise ValueError(f"文件大小超过 {max_size} MB")
    try:
        with Image.open(file_path) as im:
            im.load()
            return (im.format or "").lower()
    except Exception:  # noqa: BLE001
        raise ValueError("无效的图片")


def download_img(url: str, max_size=10) -> bytes:
    """流式下载图片（5s 超时，上限 10MB），失败抛异常"""
    chunks, size = [], 0
    with requests.get(url, timeout=5, stream=True) as resp:
        resp.raise_for_status()
        for chunk in resp.iter_content(chunk_size=64 * 1024):
            size += len(chunk)
            if size > max_size * 1024 * 1024:
                raise ValueError(f"文件大小超过 {max_size} MB")
            chunks.append(chunk)
    return b"".join(chunks)


def save_img(data: bytes, images_dir: Path) -> Path:
    """图片字节落盘到 images_dir（uuid 命名，后缀按实际格式）并校验，返回绝对路径；非图片抛异常。"""
    if len(data) > 10 * 1024 * 1024:
        raise ValueError("文件大小超过 10 MB")
    images_dir.mkdir(parents=True, exist_ok=True)
    path = images_dir / uuid.uuid4().hex
    path.write_bytes(data)
    try:
        fmt = validate_img(path)
    except Exception:
        path.unlink()
        raise
    if fmt:
        suffix = ".jpg" if fmt == "jpeg" else f".{fmt}"
        path = path.rename(path.with_suffix(suffix))
    return path.resolve()


def resolve_img_src(src: str, md_path: Path) -> str:
    """把单张图片 src 解析为本地绝对路径字符串，失败抛异常（仅原因，不含 src）：

    - http(s)（不区分大小写）：下载到 md 同级 images/；下载失败保留原 src（交给大模型识别）
    - data:image/...;base64：解码落盘到 images/
    - 本地路径（相对路径基于 md_path.parent）：必须位于同级 images/ 内，不移动不重命名，仅校验
    - 其它形式（//、ftp: 等）：抛 ValueError
    落盘文件 uuid 命名，后缀按实际格式。
    """
    if re.match(r"^https?://", src, re.IGNORECASE):
        try:
            data = download_img(src)
        except Exception:  # noqa: BLE001
            return src  # 下载失败不抛异常保留原 src 交给大模型识别
        return str(save_img(data, md_path.parent / "images"))
    if src.lower().startswith("data:image/") and ";base64," in src.lower():
        payload = re.split(r";base64,", src, maxsplit=1, flags=re.IGNORECASE)[1]
        data = base64.b64decode(re.sub(r"\s+", "", payload), validate=True)
        return str(save_img(data, md_path.parent / "images"))
    if src.startswith("//") or re.match(r"^[a-z][a-z0-9+.-]+:", src, re.IGNORECASE):
        # 协议相对地址及其它 scheme；盘符（单字母+冒号）不算 scheme
        raise ValueError("不支持的图片形式")
    path = Path(src)
    if not path.is_absolute():
        path = md_path.parent / path
    path = path.resolve()
    if not path.is_relative_to((md_path.parent / "images").resolve()):
        raise FileNotFoundError("文件不存在")
    validate_img(path)
    return str(path)


def img_messages(img: MdImg) -> list[HumanMessage]:
    """构造单张图片的 VLM 请求消息：本地路径转 base64 图片块，http 直接用 URL。"""
    src = img["src"]
    if re.match(r"^https?://", src, re.IGNORECASE):
        image_block = create_image_block(url=src)
    else:
        path = Path(src)
        mime = mimetypes.guess_type(path)[0] or "image/png"
        b64 = base64.b64encode(path.read_bytes()).decode()
        image_block = create_image_block(base64=b64, mime_type=mime)
    prompt = get_prompt(
        "desc_img", pre_text=img["pre_text"], next_text=img["next_text"]
    )
    return [HumanMessage(content_blocks=[image_block, create_text_block(prompt)])]


class VLMOutput(BaseModel):
    alt: str = Field(description="图片描述信息")


@node_wrap("md_img")
def md_img(state: OfflineState) -> OfflineState:
    task_id = state["task_id"]
    md_path = state["md_path"]
    context, imgs = extract_images(md_path)
    orig_src = {
        img["start"]: (
            img["src"]
            if len(img["src"]) <= 50
            else img["src"][:25] + "…" + img["src"][-25:]
        )
        for img in imgs
    }  # 记录原始 src（超50字符取前25后25，中间省略号），错误上报统一用它

    # 非本地图片存到本地，不合法的置为""
    for img in imgs:
        try:
            img["src"] = resolve_img_src(img["src"], md_path)
        except Exception as e:  # noqa: BLE001
            img["src"] = ""
            record_node_error(task_id, "md_img", e, f"{orig_src[img['start']]}: {e}")

    # vlm 生成 alt：跳过 src 为空和已有 alt 的
    pending = [img for img in imgs if img["src"] and not img["alt"]]
    batch_imgs, inputs = [], []
    for img in pending:
        try:
            inputs.append(img_messages(img))
            batch_imgs.append(img)
        except Exception as e:  # noqa: BLE001
            img["alt"] = ""
            record_node_error(task_id, "md_img", e, f"{orig_src[img['start']]}: {e}")
    if inputs:
        results = vlm.with_structured_output(VLMOutput).batch(
            inputs, return_exceptions=True
        )
        for img, res in zip(batch_imgs, results):
            if res is None:
                res = ValueError("模型未返回结构化结果")
            if isinstance(res, Exception):
                img["alt"] = ""
                record_node_error(
                    task_id, "md_img", res, f"{orig_src[img['start']]}: {res}"
                )
            else:
                img["alt"] = res.alt

    # 把本地图片上传到 minio
    prefix = f"{state['origin_path'].name}/images"
    try:
        clear_bucket_prefix(prefix)  # 上传前清空一次旧产物
    except Exception as e:  # noqa: BLE001
        record_node_error(task_id, "md_img", e, f"清空 {prefix} 失败: {e}")
    for img in imgs:
        src = img["src"]
        if not src or not img["alt"] or re.match(r"^https?://", src, re.IGNORECASE):
            continue  # 跳过空 src、空 alt（将被删除）和 http（下载失败保留的原 URL）
        try:
            img["src"] = upload_file_to_bucket(prefix, Path(src))
        except Exception as e:  # noqa: BLE001
            img["src"] = ""
            record_node_error(task_id, "md_img", e, f"{orig_src[img['start']]}: {e}")

    # 写回原文件
    md_path.write_text(replace_images(context, imgs), encoding="utf-8")
    
    return {}
