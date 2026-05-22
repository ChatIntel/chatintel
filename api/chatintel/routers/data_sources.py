from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db, DataSource, User
from ..dependencies import get_current_user

router = APIRouter(prefix="/data-sources", tags=["data-sources"])


class DataSourceResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    status: str
    row_count: Optional[int]
    error_message: Optional[str]
    created_at: str

    class Config:
        from_attributes = True


@router.get("", response_model=List[DataSourceResponse])
def list_data_sources(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    sources = (
        db.query(DataSource)
        .filter(DataSource.user_id == user.id)
        .order_by(DataSource.created_at.desc())
        .all()
    )
    return [
        DataSourceResponse(
            id=ds.id,
            filename=ds.filename,
            file_type=ds.file_type,
            status=ds.status,
            row_count=ds.row_count,
            error_message=ds.error_message,
            created_at=ds.created_at.isoformat(),
        )
        for ds in sources
    ]


@router.get("/{source_id}", response_model=DataSourceResponse)
def get_data_source(
    source_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ds = db.query(DataSource).filter(
        DataSource.id == source_id, DataSource.user_id == user.id
    ).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Data source not found")
    return DataSourceResponse(
        id=ds.id,
        filename=ds.filename,
        file_type=ds.file_type,
        status=ds.status,
        row_count=ds.row_count,
        error_message=ds.error_message,
        created_at=ds.created_at.isoformat(),
    )
