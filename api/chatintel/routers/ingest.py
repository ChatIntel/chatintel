import csv
import io
import json
from typing import List

from fastapi import APIRouter, File, UploadFile, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db, DataSource, User
from ..dependencies import get_current_user
from ..storage import save_file
from ..worker import process_data_source

router = APIRouter(prefix="/ingest", tags=["ingest"])

MAX_FILE_SIZE = 32 * 1024 * 1024  # 32MB
SNIFF_BYTES = 64 * 1024


class IngestResult(BaseModel):
    filename: str
    data_source_id: str
    status: str
    message: str


def _read_head(file: UploadFile, n: int = SNIFF_BYTES) -> bytes:
    file.file.seek(0)
    head = file.file.read(n)
    file.file.seek(0)
    return head


def _is_csv(sample: bytes) -> bool:
    try:
        text = io.StringIO(sample.decode(errors="ignore"))
        dialect = csv.Sniffer().sniff(text.read(1024))
        text.seek(0)
        rows = list(csv.reader(text, dialect))
        return len(rows) >= 2 and len(set(len(r) for r in rows[:5] if r)) == 1
    except Exception:
        return False


def _is_json(sample: bytes) -> bool:
    text = sample.lstrip().decode(errors="ignore")
    if not text or text[0] not in ("{", "["):
        return False
    try:
        json.loads(text)
        return True
    except Exception:
        return False


def _is_jsonl(sample: bytes) -> bool:
    lines = [l.strip() for l in sample.decode(errors="ignore").splitlines() if l.strip()]
    if not lines:
        return False
    valid = 0
    for line in lines[:20]:
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                valid += 1
        except Exception:
            return False
    return valid >= 1


def _get_size(file: UploadFile) -> int:
    pos = file.file.tell()
    file.file.seek(0, 2)
    size = file.file.tell()
    file.file.seek(pos)
    return size


async def _process_upload(
    file: UploadFile, file_type: str, user: User, db: Session
) -> IngestResult:
    if _get_size(file) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail=f"{file.filename}: exceeds 32MB limit")

    head = _read_head(file)
    validators = {"csv": _is_csv, "json": _is_json, "jsonl": _is_jsonl}
    if not validators[file_type](head):
        raise HTTPException(status_code=422, detail=f"{file.filename}: invalid {file_type.upper()} structure")

    contents = await file.read()
    path = save_file(contents, user.id, file_type)

    ds = DataSource(
        user_id=user.id,
        filename=file.filename or f"upload.{file_type}",
        file_path=path,
        file_type=file_type,
        status="pending",
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)

    process_data_source.delay(ds.id)

    return IngestResult(
        filename=file.filename or "",
        data_source_id=ds.id,
        status="queued",
        message="File queued for processing",
    )


@router.post("/csv", response_model=List[IngestResult])
async def ingest_csv(
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return [await _process_upload(f, "csv", user, db) for f in files]


@router.post("/json", response_model=List[IngestResult])
async def ingest_json(
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return [await _process_upload(f, "json", user, db) for f in files]


@router.post("/jsonl", response_model=List[IngestResult])
async def ingest_jsonl(
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return [await _process_upload(f, "jsonl", user, db) for f in files]
