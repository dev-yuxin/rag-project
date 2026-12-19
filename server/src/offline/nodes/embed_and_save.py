from src.storage.milvus import chunk_collection_name, client, entity_collection_name
from src.type import OfflineState
from src.utils.embed_utils import embed_text, embed_texts
from src.utils.node_utils import node_wrap, record_node_error


@node_wrap("embed_and_save")
def embed_and_save(state: OfflineState) -> OfflineState:
    task_id = state["task_id"]
    entity_name = state["entity_name"]
    filename = state["origin_path"].name
    origin_url = state["origin_url"]
    chunks = state["chunks"]

    # 清理旧实体，失败直接抛异常终止
    client.delete(entity_collection_name, filter=f'filename == "{filename}"')

    # 向量化实体名并落库
    try:
        embedding = embed_text(entity_name)
        client.insert(
            entity_collection_name,
            [
                {
                    "origin_url": origin_url,
                    "filename": filename,
                    "entity_name": entity_name,
                    "dense_vector": embedding["dense"],
                    "sparse_vector": embedding["sparse"],
                }
            ],
        )
    except Exception as error:
        record_node_error(
            task_id, "embed_and_save", error, f"{entity_name} 向量化失败", stop=True
        )
        raise

    # 向量化 chunks 并落库
    if not chunks:
        return {}

    # 清理旧分块，失败直接抛异常终止，避免插入后产生重复数据
    client.delete(chunk_collection_name, filter=f'metadata["filename"] == "{filename}"')

    batch_size = 32
    success = 0
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i : i + batch_size]
        try:
            embeddings = embed_texts([chunk["content"] for chunk in batch])
            client.insert(
                chunk_collection_name,
                [
                    {
                        "content": chunk["content"],
                        "dense_vector": dense,
                        "sparse_vector": sparse,
                        "entity_name": entity_name,
                        "metadata": {
                            "filename": filename,
                            "origin_url": origin_url,
                            "cur_title": chunk["cur_title"],
                            "all_titles": chunk["all_titles"],
                        },
                    }
                    for chunk, dense, sparse in zip(
                        batch, embeddings["dense"], embeddings["sparse"]
                    )
                ],
            )
            success += len(batch)
        except Exception as error:  # noqa: BLE001
            text = batch[0]["content"]
            brief = text if len(text) <= 50 else text[:25] + "…" + text[-25:]
            record_node_error(
                task_id,
                "embed_and_save",
                error,
                f"分块向量化失败: {brief}",
            )
    if not success:
        raise RuntimeError("分块向量化全部失败")

    return {}
