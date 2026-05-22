from typing import List, Optional
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db, Label, ConversationLabel, Conversation, User
from ..dependencies import get_current_user

router = APIRouter(prefix="/labels", tags=["labels"])


class LabelResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    conversation_count: int
    created_at: str


class LabelsListResponse(BaseModel):
    labels: List[LabelResponse]


class CreateLabelRequest(BaseModel):
    name: str
    description: Optional[str] = None


class AssignLabelRequest(BaseModel):
    label_id: str


def _label_response(label: Label, db: Session) -> LabelResponse:
    count = (
        db.query(func.count(ConversationLabel.conversation_id))
        .filter(ConversationLabel.label_id == label.id)
        .scalar()
        or 0
    )
    return LabelResponse(
        id=label.id,
        name=label.name,
        description=label.description,
        conversation_count=count,
        created_at=label.created_at.isoformat(),
    )


@router.get("", response_model=LabelsListResponse)
def list_labels(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    labels = db.query(Label).filter(Label.user_id == user.id).order_by(Label.name).all()
    return LabelsListResponse(labels=[_label_response(l, db) for l in labels])


@router.post("", response_model=LabelResponse, status_code=201)
def create_label(
    body: CreateLabelRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if db.query(Label).filter(Label.user_id == user.id, Label.name == body.name.strip()).first():
        raise HTTPException(status_code=409, detail="Label name already exists")
    label = Label(user_id=user.id, name=body.name.strip(), description=body.description)
    db.add(label)
    db.commit()
    db.refresh(label)
    return _label_response(label, db)


@router.delete("/{label_id}", status_code=204)
def delete_label(
    label_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    label = db.query(Label).filter(Label.id == label_id, Label.user_id == user.id).first()
    if not label:
        raise HTTPException(status_code=404, detail="Label not found")
    db.delete(label)
    db.commit()


@router.post("/conversations/{conversation_id}/assign", status_code=200)
def assign_label(
    conversation_id: str,
    body: AssignLabelRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id, Conversation.user_id == user.id
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    label = db.query(Label).filter(Label.id == body.label_id, Label.user_id == user.id).first()
    if not label:
        raise HTTPException(status_code=404, detail="Label not found")

    existing = db.query(ConversationLabel).filter(
        ConversationLabel.conversation_id == conv.id,
        ConversationLabel.label_id == label.id,
    ).first()
    if not existing:
        db.add(ConversationLabel(
            conversation_id=conv.id,
            label_id=label.id,
            classified_at=datetime.now(timezone.utc),
        ))
        db.commit()
    return {"ok": True}


@router.delete("/conversations/{conversation_id}/assign/{label_id}", status_code=204)
def remove_label(
    conversation_id: str,
    label_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id, Conversation.user_id == user.id
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    cl = db.query(ConversationLabel).filter(
        ConversationLabel.conversation_id == conv.id,
        ConversationLabel.label_id == label_id,
    ).first()
    if cl:
        db.delete(cl)
        db.commit()
