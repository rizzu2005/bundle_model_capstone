"""Persistence for browser-scoped Advisor conversations."""

from hashlib import sha256
import re
from uuid import UUID

from psycopg2.extras import Json

import operations as db


PAGE_SIZE = 20
PRIVATE_TEXT = re.compile(
    r"(?i)\bAIza[\w-]{20,}\b|\bpostgres(?:ql)?://[^\s]+"
    r"|\b(?:password|api[_ -]?key|token|secret|database_url)\s*[:=]\s*\S+"
)


def session_hash(authorization):
    match = re.fullmatch(r"Bearer ([a-f0-9]{64})", authorization or "")
    return sha256(match[1].encode()).hexdigest() if match else None


def turn_request(value):
    revision, request_id = value.split(":", 1)
    revision = int(revision)
    if not 0 <= revision < 2**63 - 1:
        raise ValueError("Invalid revision")
    return revision, str(UUID(request_id))


def revision_for(cursor, session):
    cursor.execute("SELECT revision FROM chat_sessions WHERE session_hash = %s", (session,))
    row = cursor.fetchone()
    return row["revision"] if row else 0


def turns(cursor, session, *, before=2**63 - 1, limit=PAGE_SIZE):
    cursor.execute("""
        SELECT sequence, question, reply, presentation, created_at FROM chat_turns
        WHERE session_hash = %s AND sequence < %s
        ORDER BY sequence DESC LIMIT %s
    """, (session, before, limit))
    return cursor.fetchall()


def messages(rows):
    return [
        {"id": f"{row['sequence']}-{role}", "role": role, "text": row[field],
         "presentation": row["presentation"] if role == "model" else None,
         "created_at": row["created_at"].isoformat()}
        for row in reversed(rows)
        for role, field in (("user", "question"), ("model", "reply"))
    ]


def page(session, before):
    with db.transaction() as cursor:
        revision = revision_for(cursor, session)
        rows = turns(cursor, session, before=before, limit=PAGE_SIZE + 1)
    return {
        "revision": revision,
        "messages": messages(rows[:PAGE_SIZE]),
        "before": rows[PAGE_SIZE - 1]["sequence"] if len(rows) > PAGE_SIZE else None,
    }


def read_context(session, request_id):
    with db.transaction() as cursor:
        revision = revision_for(cursor, session)
        cursor.execute("""
            SELECT sequence, question, reply, presentation FROM chat_turns
            WHERE session_hash = %s AND request_id = %s
        """, (session, request_id))
        existing = cursor.fetchone()
        return revision, existing, [] if existing else turns(cursor, session, limit=3)


def save(session, revision, request_id, question, reply, presentation):
    with db.transaction(write=True) as cursor:
        cursor.execute("""
            INSERT INTO chat_sessions (session_hash) VALUES (%s)
            ON CONFLICT DO NOTHING
        """, (session,))
        cursor.execute("""
            UPDATE chat_sessions SET revision = revision + 1
            WHERE session_hash = %s AND revision = %s RETURNING revision
        """, (session, revision))
        updated = cursor.fetchone()
        if not updated:
            return None
        cursor.execute("""
            INSERT INTO chat_turns (session_hash, sequence, request_id, question, reply, presentation)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (session, updated["revision"], request_id, question, reply, Json(presentation)))
        return updated["revision"]


def clear(session):
    with db.transaction(write=True) as cursor:
        cursor.execute("""
            INSERT INTO chat_sessions (session_hash, revision) VALUES (%s, 1)
            ON CONFLICT (session_hash) DO UPDATE SET revision = chat_sessions.revision + 1
            RETURNING revision
        """, (session,))
        revision = cursor.fetchone()["revision"]
        cursor.execute("DELETE FROM chat_turns WHERE session_hash = %s", (session,))
        return revision
