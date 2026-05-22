from datetime import datetime, timedelta, timezone
from typing import List, Optional
from enum import Enum

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from ..database import get_db, Conversation, ConversationLabel, Label, User
from ..dependencies import get_current_user

router = APIRouter(prefix="/conversations", tags=["conversations"])


class TimeRange(str, Enum):
    H24 = "24h"
    D7 = "7d"
    D30 = "30d"
    D90 = "90d"
    ALL = "all"


class LabelBrief(BaseModel):
    id: str
    name: str


class ConversationResponse(BaseModel):
    id: str
    conversation_id: str
    external_user_id: Optional[str]
    platform: Optional[str]
    status: Optional[str]
    sentiment: Optional[str]
    satisfaction_score: Optional[float]
    message_count: Optional[int]
    start_time: Optional[str]
    end_time: Optional[str]
    duration_seconds: Optional[float]
    labels: List[LabelBrief]
    created_at: str


class ConversationDetailResponse(ConversationResponse):
    messages: Optional[list]


class ConversationListResponse(BaseModel):
    conversations: List[ConversationResponse]
    total: int
    skip: int
    limit: int
    total_pages: int


def _cutoff(time_range: TimeRange) -> Optional[datetime]:
    now = datetime.now(timezone.utc)
    mapping = {
        TimeRange.H24: now - timedelta(hours=24),
        TimeRange.D7: now - timedelta(days=7),
        TimeRange.D30: now - timedelta(days=30),
        TimeRange.D90: now - timedelta(days=90),
    }
    return mapping.get(time_range)


def _to_response(conv: Conversation) -> ConversationResponse:
    labels = [
        LabelBrief(id=cl.label.id, name=cl.label.name)
        for cl in conv.conversation_labels
        if cl.label
    ]
    return ConversationResponse(
        id=conv.id,
        conversation_id=conv.conversation_id,
        external_user_id=conv.external_user_id,
        platform=conv.platform,
        status=conv.status,
        sentiment=conv.sentiment,
        satisfaction_score=float(conv.satisfaction_score) if conv.satisfaction_score is not None else None,
        message_count=conv.message_count,
        start_time=conv.start_time.isoformat() if conv.start_time else None,
        end_time=conv.end_time.isoformat() if conv.end_time else None,
        duration_seconds=float(conv.duration_seconds) if conv.duration_seconds is not None else None,
        labels=labels,
        created_at=conv.created_at.isoformat(),
    )


@router.get("", response_model=ConversationListResponse)
def list_conversations(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: Optional[str] = Query(None),
    label_ids: Optional[List[str]] = Query(None),
    time_range: TimeRange = Query(TimeRange.ALL),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = (
        db.query(Conversation)
        .options(joinedload(Conversation.conversation_labels).joinedload(ConversationLabel.label))
        .filter(Conversation.user_id == user.id)
    )

    if status:
        q = q.filter(Conversation.status == status)

    cutoff = _cutoff(time_range)
    if cutoff:
        q = q.filter(Conversation.end_time >= cutoff)

    if label_ids:
        q = q.filter(
            Conversation.id.in_(
                db.query(ConversationLabel.conversation_id).filter(
                    ConversationLabel.label_id.in_(label_ids)
                )
            )
        )

    total = q.count()
    convs = q.order_by(Conversation.end_time.desc().nullslast()).offset(skip).limit(limit).all()
    total_pages = max(1, (total + limit - 1) // limit)

    return ConversationListResponse(
        conversations=[_to_response(c) for c in convs],
        total=total,
        skip=skip,
        limit=limit,
        total_pages=total_pages,
    )


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
def get_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conv = (
        db.query(Conversation)
        .options(joinedload(Conversation.conversation_labels).joinedload(ConversationLabel.label))
        .filter(Conversation.id == conversation_id, Conversation.user_id == user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    base = _to_response(conv)
    return ConversationDetailResponse(
        **base.model_dump(),
        messages=conv.messages or [],
    )
