import csv
import io
import json
import logging
from datetime import datetime, timezone
from typing import Any

from celery import Celery
from sqlalchemy.orm import Session

from .config import settings
from .database import SessionLocal, Conversation, DataSource
from .storage import read_file

celery_app = Celery("chatintel", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.task_serializer = "json"

logger = logging.getLogger(__name__)


def _parse_dt(value: Any):
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(str(value), fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def _rows_to_conversations(rows: list[dict], user_id: str) -> list[dict]:
    conversations = {}
    for row in rows:
        cid = str(row.get("conversation_id") or row.get("session_id") or row.get("id") or "")
        if not cid:
            continue
        if cid not in conversations:
            conversations[cid] = {
                "conversation_id": cid,
                "user_id": user_id,
                "external_user_id": str(row.get("user_id") or row.get("customer_id") or ""),
                "platform": str(row.get("platform") or row.get("channel") or ""),
                "status": str(row.get("status") or row.get("resolution_status") or ""),
                "sentiment": str(row.get("sentiment") or row.get("conversation_sentiment") or ""),
                "satisfaction_score": row.get("satisfaction_score") or row.get("csat_score"),
                "start_time": _parse_dt(row.get("start_time") or row.get("created_at")),
                "end_time": _parse_dt(row.get("end_time") or row.get("updated_at")),
                "messages": [],
            }
        # If row has message content, append to messages list
        msg_role = row.get("role") or row.get("sender") or row.get("author")
        msg_content = row.get("content") or row.get("message") or row.get("text")
        if msg_role and msg_content:
            conversations[cid]["messages"].append({
                "role": str(msg_role),
                "content": str(msg_content),
                "timestamp": str(row.get("timestamp") or row.get("created_at") or ""),
            })
    result = []
    for conv in conversations.values():
        messages = conv["messages"]
        conv["message_count"] = len(messages)
        if conv["start_time"] and conv["end_time"]:
            delta = conv["end_time"] - conv["start_time"]
            conv["duration_seconds"] = delta.total_seconds()
        else:
            conv["duration_seconds"] = None
        result.append(conv)
    return result


def _parse_file(data: bytes, file_type: str) -> list[dict]:
    if file_type == "csv":
        text = data.decode("utf-8", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        return [dict(row) for row in reader]
    elif file_type == "jsonl":
        rows = []
        for line in data.decode("utf-8", errors="replace").splitlines():
            line = line.strip()
            if line:
                rows.append(json.loads(line))
        return rows
    else:  # json
        parsed = json.loads(data.decode("utf-8", errors="replace"))
        if isinstance(parsed, list):
            return parsed
        if isinstance(parsed, dict):
            # Could be {"conversations": [...]} or similar wrapper
            for key in ("conversations", "data", "records", "items"):
                if key in parsed and isinstance(parsed[key], list):
                    return parsed[key]
            return [parsed]
        return []


@celery_app.task(bind=True, max_retries=3)
def process_data_source(self, data_source_id: str):
    db: Session = SessionLocal()
    try:
        ds = db.query(DataSource).filter(DataSource.id == data_source_id).first()
        if not ds:
            return

        ds.status = "processing"
        db.commit()

        data = read_file(ds.file_path)
        rows = _parse_file(data, ds.file_type)
        convs = _rows_to_conversations(rows, ds.user_id)

        inserted = 0
        for conv_data in convs:
            existing = db.query(Conversation).filter(
                Conversation.user_id == ds.user_id,
                Conversation.conversation_id == conv_data["conversation_id"],
            ).first()
            if existing:
                continue
            db.add(Conversation(**conv_data))
            inserted += 1

        ds.status = "completed"
        ds.row_count = inserted
        db.commit()
        logger.info(f"data_source {data_source_id}: inserted {inserted} conversations")

    except Exception as exc:
        db.rollback()
        ds = db.query(DataSource).filter(DataSource.id == data_source_id).first()
        if ds:
            ds.status = "failed"
            ds.error_message = str(exc)
            db.commit()
        logger.error(f"data_source {data_source_id} failed: {exc}", exc_info=True)
        raise self.retry(exc=exc, countdown=30)
    finally:
        db.close()
