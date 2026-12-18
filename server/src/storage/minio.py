import json
import mimetypes
import os
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv
from minio import Minio
from minio.deleteobjects import DeleteObject

load_dotenv(override=True)

endpoint = os.getenv("MINIO_ENDPOINT")
access_key = os.getenv("MINIO_ACCESS_KEY")
secret_key = os.getenv("MINIO_SECRET_KEY")
bucket_name = os.getenv("BUCKET_NAME")
secure = os.getenv("SECURE", "").strip().lower() in ["true", "1"]

client = Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=secure)


def init_bucket():
    if not client.bucket_exists(bucket_name):
        client.make_bucket(bucket_name)
    client.set_bucket_policy(
        bucket_name,
        json.dumps(
            {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Principal": {"AWS": ["*"]},
                        "Action": ["s3:GetObject"],
                        "Resource": [f"arn:aws:s3:::{bucket_name}/*"],
                    }
                ],
            }
        ),
    )


def upload_file_to_bucket(prefix: str, file_path: Path):
    prefix_name = prefix.strip().strip("/")
    object_name = (
        file_path.name if not prefix_name else f"{prefix_name}/{file_path.name}"
    )
    client.fput_object(
        bucket_name,
        object_name,
        file_path,
        content_type=mimetypes.guess_type(file_path)[0] or "application/octet-stream",
    )
    scheme = "https" if secure else "http"
    return f"{scheme}://{endpoint}/{bucket_name}/{quote(object_name, safe='/')}"


def clear_bucket_prefix(prefix: str) -> int:
    prefix = prefix.strip().strip("/")
    if not prefix:
        return 0
    names = [
        obj.object_name
        for obj in client.list_objects(bucket_name, prefix=f"{prefix}/", recursive=True)
    ]
    if not names:
        return 0
    for err in client.remove_objects(bucket_name, [DeleteObject(n) for n in names]):
        raise err
    return len(names)
