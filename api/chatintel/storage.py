import os
import uuid
from pathlib import Path
from datetime import datetime, timezone

from .config import settings


def _local_path(user_id: str, extension: str) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    filename = f"{ts}_{uuid.uuid4().hex[:8]}.{extension}"
    dir_path = Path(settings.storage_local_path) / user_id
    dir_path.mkdir(parents=True, exist_ok=True)
    return str(dir_path / filename)


def save_file(data: bytes, user_id: str, extension: str) -> str:
    if settings.storage_backend == "s3":
        return _save_s3(data, user_id, extension)
    return _save_local(data, user_id, extension)


def _save_local(data: bytes, user_id: str, extension: str) -> str:
    path = _local_path(user_id, extension)
    with open(path, "wb") as f:
        f.write(data)
    return path


def _save_s3(data: bytes, user_id: str, extension: str) -> str:
    import boto3
    ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    key = f"{user_id}/{ts}_{uuid.uuid4().hex[:8]}.{extension}"
    client = boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint_url,
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
    )
    client.put_object(Bucket=settings.s3_bucket_name, Key=key, Body=data)
    return f"s3://{settings.s3_bucket_name}/{key}"


def read_file(path: str) -> bytes:
    if path.startswith("s3://"):
        return _read_s3(path)
    with open(path, "rb") as f:
        return f.read()


def _read_s3(path: str) -> bytes:
    import boto3
    parts = path[5:].split("/", 1)
    bucket, key = parts[0], parts[1]
    client = boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint_url,
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
    )
    resp = client.get_object(Bucket=bucket, Key=key)
    return resp["Body"].read()
