from datetime import datetime, timedelta, timezone
from typing import List, Optional
from enum import Enum

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, cast, Date
from sqlalchemy.orm import Session

from ..database import get_db, Conversation, ConversationLabel, Label, User
from ..dependencies import get_current_user

router = APIRouter(tags=["metrics"])


class TimeRange(str, Enum):
    H24 = "24h"
    D7 = "7d"
    D30 = "30d"
    D90 = "90d"
    ALL = "all"


class SummaryMetrics(BaseModel):
    total_conversations: int
    unique_users: int


class DailyConversation(BaseModel):
    date: str
    count: int
    label_name: Optional[str] = None


class DashboardMetrics(BaseModel):
    summary: SummaryMetrics
    daily_conversations: List[DailyConversation]


def _cutoff(time_range: TimeRange) -> Optional[datetime]:
    now = datetime.now(timezone.utc)
    mapping = {
        TimeRange.H24: now - timedelta(hours=24),
        TimeRange.D7: now - timedelta(days=7),
        TimeRange.D30: now - timedelta(days=30),
        TimeRange.D90: now - timedelta(days=90),
    }
    return mapping.get(time_range)


@router.get("/dashboard-metrics", response_model=DashboardMetrics)
def get_dashboard_metrics(
    time_range: TimeRange = Query(...),
    label_ids: Optional[List[str]] = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    base_q = db.query(Conversation).filter(Conversation.user_id == user.id)

    cutoff = _cutoff(time_range)
    if cutoff:
        base_q = base_q.filter(Conversation.start_time >= cutoff)

    if label_ids:
        base_q = base_q.filter(
            Conversation.id.in_(
                db.query(ConversationLabel.conversation_id).filter(
                    ConversationLabel.label_id.in_(label_ids)
                )
            )
        )

    total = base_q.count()
    unique_users = (
        base_q.with_entities(func.count(func.distinct(Conversation.external_user_id))).scalar() or 0
    )

    # Daily counts grouped by label for stacked chart
    daily_q = (
        db.query(
            cast(Conversation.start_time, Date).label("date"),
            Label.name.label("label_name"),
            func.count(func.distinct(Conversation.id)).label("count"),
        )
        .outerjoin(ConversationLabel, ConversationLabel.conversation_id == Conversation.id)
        .outerjoin(Label, (Label.id == ConversationLabel.label_id) & (Label.user_id == user.id))
        .filter(Conversation.user_id == user.id)
    )

    if cutoff:
        daily_q = daily_q.filter(Conversation.start_time >= cutoff)

    daily_rows = (
        daily_q.group_by("date", Label.name)
        .order_by("date")
        .all()
    )

    daily_conversations = [
        DailyConversation(
            date=row.date.isoformat() if row.date else "",
            count=row.count or 0,
            label_name=row.label_name,
        )
        for row in daily_rows
        if row.date
    ]

    return DashboardMetrics(
        summary=SummaryMetrics(
            total_conversations=total,
            unique_users=unique_users,
        ),
        daily_conversations=daily_conversations,
    )
