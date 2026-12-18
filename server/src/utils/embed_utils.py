import os
from typing import TypedDict

import torch
from dotenv import load_dotenv
from pymilvus.model.hybrid import BGEM3EmbeddingFunction

load_dotenv(override=True)

bge_m3 = BGEM3EmbeddingFunction(
    model_name=os.getenv("BGE_M3_DIR"),
    use_fp16=torch.cuda.is_available(),
    return_dense=True,
    return_sparse=True,
)


class Embeddings(TypedDict):
    dense: list[list[float]]
    sparse: list[dict[int, float]]


class Embedding(TypedDict):
    dense: list[float]
    sparse: dict[int, float]


def embed_texts(texts: list[str]) -> Embeddings:
    output = bge_m3.encode_documents(texts)
    return {
        "dense": [v.tolist() for v in output["dense"]],
        "sparse": [
            dict(zip(row.indices.tolist(), row.data.tolist()))
            for row in output["sparse"]
        ],
    }


def embed_text(text: str) -> Embedding:
    output = bge_m3.encode_queries([text])
    row = output["sparse"][0]
    return {
        "dense": output["dense"][0].tolist(),
        "sparse": dict(zip(row.indices.tolist(), row.data.tolist())),
    }
