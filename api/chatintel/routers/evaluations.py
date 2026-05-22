import json
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db, Conversation, Evaluation, User
from ..dependencies import get_current_user
from ..config import settings

router = APIRouter(prefix="/evaluations", tags=["evaluations"])
logger = logging.getLogger(__name__)

CRITERIA_PROMPTS = {
    "helpfulness": "Rate how helpful the assistant was in resolving the user's request (0-10).",
    "tone": "Rate the tone and professionalism of the assistant responses (0-10).",
    "resolution": "Rate whether the conversation reached a satisfactory resolution (0-10).",
    "clarity": "Rate the clarity and understandability of the assistant responses (0-10).",
}


class RunEvaluationRequest(BaseModel):
    conversation_ids: List[str]
    criteria: List[str]
    model: Optional[str] = None


class EvaluationResponse(BaseModel):
    id: str
    conversation_id: str
    evaluator_model: str
    criteria: str
    score: Optional[float]
    reasoning: Optional[str]
    created_at: str


class RunEvaluationResponse(BaseModel):
    queued: int
    message: str


def _format_messages(messages: list) -> str:
    if not messages:
        return "(no messages)"
    lines = []
    for m in messages:
        role = str(m.get("role", "unknown")).upper()
        content = str(m.get("content", ""))
        lines.append(f"{role}: {content}")
    return "\n".join(lines)


def _run_single_evaluation(
    conversation: Conversation,
    criteria: str,
    model: str,
    user_id: str,
    db: Session,
):
    import litellm

    criteria_instruction = CRITERIA_PROMPTS.get(
        criteria, f"Evaluate the conversation for '{criteria}' on a scale of 0-10."
    )
    transcript = _format_messages(conversation.messages or [])

    prompt = f"""You are an expert conversation quality evaluator.

Criteria: {criteria_instruction}

Conversation transcript:
{transcript}

Respond with a JSON object with exactly these fields:
- "score": a number between 0 and 10 (decimals allowed)
- "reasoning": a brief explanation (1-3 sentences)

Example: {{"score": 7.5, "reasoning": "The assistant resolved the issue but took multiple turns."}}

Respond ONLY with the JSON object, no markdown."""

    try:
        response = litellm.completion(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=300,
        )
        raw = response.choices[0].message.content.strip()
        data = json.loads(raw)
        score = float(data.get("score", 0))
        reasoning = str(data.get("reasoning", ""))
    except Exception as e:
        logger.error(f"LLM eval failed for conversation {conversation.id}: {e}")
        score = None
        reasoning = f"Evaluation failed: {e}"

    eval_record = Evaluation(
        conversation_id=conversation.id,
        user_id=user_id,
        evaluator_model=model,
        criteria=criteria,
        score=score,
        reasoning=reasoning,
    )
    db.add(eval_record)
    db.commit()


def _run_evaluations_background(
    conversation_ids: List[str],
    criteria_list: List[str],
    model: str,
    user_id: str,
):
    db = None
    try:
        from ..database import SessionLocal
        db = SessionLocal()
        for conv_id in conversation_ids:
            conv = db.query(Conversation).filter(
                Conversation.id == conv_id, Conversation.user_id == user_id
            ).first()
            if not conv:
                continue
            for criteria in criteria_list:
                _run_single_evaluation(conv, criteria, model, user_id, db)
    except Exception as e:
        logger.error(f"Background evaluation error: {e}", exc_info=True)
    finally:
        if db:
            db.close()


@router.post("/run", response_model=RunEvaluationResponse)
def run_evaluation(
    body: RunEvaluationRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    valid_criteria = list(CRITERIA_PROMPTS.keys())
    for c in body.criteria:
        if c not in valid_criteria:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown criteria '{c}'. Valid: {valid_criteria}",
            )

    model = body.model or settings.default_llm_model
    total = len(body.conversation_ids) * len(body.criteria)

    background_tasks.add_task(
        _run_evaluations_background,
        body.conversation_ids,
        body.criteria,
        model,
        user.id,
    )

    return RunEvaluationResponse(
        queued=total,
        message=f"Queued {total} evaluation(s). Results will appear shortly.",
    )


@router.get("/criteria")
def list_criteria():
    return {"criteria": list(CRITERIA_PROMPTS.keys()), "descriptions": CRITERIA_PROMPTS}


@router.get("/conversations/{conversation_id}", response_model=List[EvaluationResponse])
def get_conversation_evaluations(
    conversation_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id, Conversation.user_id == user.id
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    evals = (
        db.query(Evaluation)
        .filter(Evaluation.conversation_id == conv.id, Evaluation.user_id == user.id)
        .order_by(Evaluation.created_at.desc())
        .all()
    )
    return [
        EvaluationResponse(
            id=e.id,
            conversation_id=e.conversation_id,
            evaluator_model=e.evaluator_model,
            criteria=e.criteria,
            score=float(e.score) if e.score is not None else None,
            reasoning=e.reasoning,
            created_at=e.created_at.isoformat(),
        )
        for e in evals
    ]
