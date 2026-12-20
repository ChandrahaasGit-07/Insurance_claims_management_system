import re
from pathlib import Path
from uuid import uuid4

import aiofiles
from fastapi import UploadFile

from app.config import settings
from app.constants import ALLOWED_EXTENSIONS, ALLOWED_MIME_TYPES
from app.exceptions import bad_request


_SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


def _safe_original_name(filename: str | None) -> str:
    raw = Path(filename or "upload").name
    cleaned = _SAFE_NAME.sub("_", raw).strip("._")
    return cleaned or "upload"


async def save_upload(claim_id: str, upload: UploadFile) -> dict:
    original_name = _safe_original_name(upload.filename)
    extension = Path(original_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise bad_request("UNSUPPORTED_FILE_TYPE", "Only PDF, JPG, JPEG, and PNG files are allowed.")
    if upload.content_type not in ALLOWED_MIME_TYPES:
        raise bad_request("INVALID_MIME_TYPE", "The uploaded file content type is not allowed.")

    maximum = settings.max_file_size_mb * 1024 * 1024
    claim_folder = settings.upload_dir / claim_id
    claim_folder.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid4().hex}{extension}"
    target = claim_folder / stored_name
    size = 0

    try:
        async with aiofiles.open(target, "wb") as output:
            while chunk := await upload.read(1024 * 1024):
                size += len(chunk)
                if size > maximum:
                    raise bad_request(
                        "FILE_TOO_LARGE",
                        f"Each file must be {settings.max_file_size_mb} MB or smaller.",
                    )
                await output.write(chunk)
    except Exception:
        if target.exists():
            target.unlink(missing_ok=True)
        raise
    finally:
        await upload.close()

    if size == 0:
        target.unlink(missing_ok=True)
        raise bad_request("EMPTY_FILE", "The uploaded file is empty.")

    return {
        "original_file_name": original_name,
        "stored_file_name": stored_name,
        "file_path": str(target.resolve()),
        "mime_type": upload.content_type,
        "file_size": size,
    }


def remove_file(file_path: str) -> None:
    path = Path(file_path)
    if path.exists() and path.is_file():
        path.unlink()
