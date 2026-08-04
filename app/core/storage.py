from __future__ import annotations

import shutil
from pathlib import Path
from uuid import uuid4

from app.core.config import get_settings
from app.core.exceptions import Failures

try:
    import boto3
except Exception:  # pragma: no cover - optional production dependency
    boto3 = None


class StorageService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def upload_bytes(self, content: bytes, filename: str, content_type: str) -> str:
        if content_type not in self.settings.allowed_upload_content_types:
            raise Failures.validation("Unsupported file type")
        max_bytes = self.settings.max_upload_size_mb * 1024 * 1024
        if len(content) > max_bytes:
            raise Failures.validation("File size exceeds upload limit")
        key = f"{self.settings.s3_key_prefix}/{uuid4().hex}-{filename}".replace("\\", "/")
        if self.settings.storage_backend.lower() == "s3":
            return self._upload_s3(content, key, content_type)
        return self._upload_local(content, key)

    def _upload_local(self, content: bytes, key: str) -> str:
        destination = Path(self.settings.upload_dir) / key
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("wb") as stream:
            stream.write(content)
        return f"/{destination.as_posix()}"

    def _upload_s3(self, content: bytes, key: str, content_type: str) -> str:
        if boto3 is None:
            raise Failures.validation("boto3 is required for S3 storage")
        if not self.settings.s3_bucket_name:
            raise Failures.validation("S3 bucket is not configured")
        client = boto3.client(
            "s3",
            region_name=self.settings.aws_region,
            aws_access_key_id=self.settings.aws_access_key_id,
            aws_secret_access_key=self.settings.aws_secret_access_key,
            aws_session_token=self.settings.aws_session_token,
            endpoint_url=self.settings.s3_endpoint_url,
        )
        extra_args = {"ContentType": content_type}
        if self.settings.s3_acl:
            extra_args["ACL"] = self.settings.s3_acl
        client.put_object(Bucket=self.settings.s3_bucket_name, Key=key, Body=content, **extra_args)
        if self.settings.s3_public_base_url:
            return f"{self.settings.s3_public_base_url.rstrip('/')}/{key}"
        return f"https://{self.settings.s3_bucket_name}.s3.{self.settings.aws_region}.amazonaws.com/{key}"

    def copy_local_seed_image(self, source: Path, filename: str) -> str:
        key = f"{self.settings.s3_key_prefix}/{uuid4().hex}-{filename}"
        destination = Path(self.settings.upload_dir) / key
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        return f"/{destination.as_posix()}"
