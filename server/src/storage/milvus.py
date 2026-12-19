import os

from dotenv import load_dotenv
from pymilvus import DataType, MilvusClient

load_dotenv(override=True)

milvus_uri = os.getenv("MILVUS_URI")
db_name = os.getenv("MILVUS_DATABASE")
entity_collection_name = os.getenv("MILVUS_ENTITY_COLLECTION")
chunk_collection_name = os.getenv("MILVUS_CHUNK_COLLECTION")
dim = int(os.getenv("BGE_M3_DIM", "1024"))

client = MilvusClient(uri=milvus_uri)


def init_milvus():
    if db_name not in client.list_databases():
        client.create_database(db_name=db_name)
    client.use_database(db_name)
    init_entity_collection()
    init_chunk_collection()


def init_entity_collection():
    if client.has_collection(entity_collection_name):
        return
    schema = client.create_schema(auto_id=True, enable_dynamic_field=False)
    schema.add_field("doc_id", DataType.INT64, is_primary=True)
    schema.add_field("origin_url", DataType.VARCHAR, max_length=4096)
    schema.add_field("filename", DataType.VARCHAR, max_length=2048)
    schema.add_field("entity_name", DataType.VARCHAR, max_length=512)
    schema.add_field("dense_vector", DataType.FLOAT_VECTOR, dim=dim)
    schema.add_field("sparse_vector", DataType.SPARSE_FLOAT_VECTOR)

    # 实体数量少，暴力检索
    index_params = client.prepare_index_params()
    index_params.add_index("dense_vector", index_type="FLAT", metric_type="COSINE")
    index_params.add_index(
        "sparse_vector", index_type="SPARSE_INVERTED_INDEX", metric_type="IP"
    )

    client.create_collection(
        entity_collection_name, schema=schema, index_params=index_params
    )


def init_chunk_collection():
    if client.has_collection(chunk_collection_name):
        return
    schema = client.create_schema(auto_id=True, enable_dynamic_field=False)
    schema.add_field("chunk_id", DataType.INT64, is_primary=True)
    schema.add_field("content", DataType.VARCHAR, max_length=8192)
    schema.add_field("dense_vector", DataType.FLOAT_VECTOR, dim=dim)
    schema.add_field("sparse_vector", DataType.SPARSE_FLOAT_VECTOR)
    schema.add_field("entity_name", DataType.VARCHAR, max_length=512)
    schema.add_field(
        "metadata", DataType.JSON
    )  # metadata: { filename, origin_url, cur_title, all_titles }

    # 分块数量多，近似检索
    index_params = client.prepare_index_params()
    index_params.add_index("dense_vector", index_type="HNSW", metric_type="COSINE")
    index_params.add_index(
        "sparse_vector", index_type="SPARSE_INVERTED_INDEX", metric_type="IP"
    )

    client.create_collection(
        chunk_collection_name, schema=schema, index_params=index_params
    )
