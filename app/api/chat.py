import asyncio
import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from google.genai import types
from pydantic import BaseModel, Field
from sqlalchemy import text

from app import config
from app.agent import MAX_STEPS, CareerAgent, _result_text
from app.api import auth
from app.database import engine
from app.llm import get_client

router = APIRouter(prefix="/api/chat", dependencies=[Depends(auth.require_user)])


def init_chat_tables():
    with engine.begin() as c:
        c.execute(text(
            "CREATE TABLE IF NOT EXISTS conversations ("
            "id VARCHAR(36) PRIMARY KEY, title VARCHAR(200), "
            "created_at VARCHAR(40), updated_at VARCHAR(40))"))
        c.execute(text(
            "CREATE TABLE IF NOT EXISTS messages ("
            "id VARCHAR(36) PRIMARY KEY, conversation_id VARCHAR(36), "
            "role VARCHAR(20), content TEXT, created_at VARCHAR(40))"))
        c.execute(text(
            "CREATE INDEX IF NOT EXISTS ix_messages_conv ON messages (conversation_id)"))


def _now():
    return datetime.now(timezone.utc).isoformat()


def _rows(sql, **params):
    with engine.connect() as c:
        return [dict(r) for r in c.execute(text(sql), params).mappings().all()]


def _exec(sql, **params):
    with engine.begin() as c:
        c.execute(text(sql), params)


def _exists(cid):
    return bool(_rows("SELECT id FROM conversations WHERE id=:i", i=cid))


def _save(cid, role, content):
    now = _now()
    _exec("INSERT INTO messages (id, conversation_id, role, content, created_at) "
          "VALUES (:id, :c, :r, :t, :n)",
          id=str(uuid.uuid4()), c=cid, r=role, t=content, n=now)
    _exec("UPDATE conversations SET updated_at=:n WHERE id=:c", n=now, c=cid)


def _seed(rows):
    out = []
    for r in rows:
        role = "user" if r["role"] == "user" else "model"
        out.append(types.Content(role=role, parts=[types.Part.from_text(text=r["content"])]))
    while out and out[0].role != "user":
        out.pop(0)
    return out


def _sse(obj):
    return "data: " + json.dumps(obj) + "\n\n"


class SendBody(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class StreamAgent(CareerAgent):
    """CareerAgent ka wahi loop, lekin events yield karta hai."""

    async def run(self, user_message):
        client = get_client()
        self._history.append(types.Content(
            role="user", parts=[types.Part.from_text(text=user_message)]))
        for _ in range(MAX_STEPS):
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=config.GEMINI_MODEL,
                contents=self._history,
                config=self._config,
            )
            content = response.candidates[0].content
            self._history.append(content)
            calls = [p.function_call for p in (content.parts or []) if p.function_call]
            if not calls:
                yield {"type": "final", "text": response.text or ""}
                return
            parts = []
            for call in calls:
                yield {"type": "tool", "name": call.name, "status": "running"}
                try:
                    result = await self._session.call_tool(call.name, dict(call.args or {}))
                    output = {"result": _result_text(result)}
                except Exception as e:
                    output = {"error": str(e)}
                yield {"type": "tool", "name": call.name, "status": "done"}
                parts.append(types.Part.from_function_response(name=call.name, response=output))
            self._history.append(types.Content(role="user", parts=parts))
        yield {"type": "final", "text": "Bahut zyada steps ho gaye. Sawal chhota karke dobara poochho."}


@router.get("/conversations")
def list_conversations():
    return {"items": _rows(
        "SELECT id, title, updated_at FROM conversations ORDER BY updated_at DESC LIMIT 50")}


@router.post("/conversations")
def create_conversation():
    cid, now = str(uuid.uuid4()), _now()
    _exec("INSERT INTO conversations (id, title, created_at, updated_at) VALUES (:i, :t, :n, :n)",
          i=cid, t="New chat", n=now)
    return {"id": cid, "title": "New chat", "updated_at": now}


@router.get("/conversations/{cid}/messages")
def get_messages(cid: str):
    if not _exists(cid):
        raise HTTPException(404, "Conversation not found")
    return {"items": _rows(
        "SELECT role, content, created_at FROM messages "
        "WHERE conversation_id=:c ORDER BY created_at", c=cid)}


@router.delete("/conversations/{cid}")
def delete_conversation(cid: str):
    if not _exists(cid):
        raise HTTPException(404, "Conversation not found")
    _exec("DELETE FROM messages WHERE conversation_id=:c", c=cid)
    _exec("DELETE FROM conversations WHERE id=:c", c=cid)
    return {"ok": True}


@router.post("/conversations/{cid}/stream")
async def stream(cid: str, body: SendBody):
    if not _exists(cid):
        raise HTTPException(404, "Conversation not found")
    recent = _rows("SELECT role, content FROM messages WHERE conversation_id=:c "
                   "ORDER BY created_at DESC LIMIT 20", c=cid)
    recent.reverse()
    _save(cid, "user", body.message)
    _exec("UPDATE conversations SET title=:t WHERE id=:c AND title='New chat'",
          t=body.message.strip()[:60], c=cid)

    async def gen():
        final = ""
        try:
            async with StreamAgent() as agent:
                agent._history = _seed(recent)
                async for ev in agent.run(body.message):
                    if ev["type"] == "final":
                        final = ev["text"]
                        for i in range(0, len(final), 40):
                            yield _sse({"type": "delta", "text": final[i:i + 40]})
                            await asyncio.sleep(0.01)
                    else:
                        yield _sse(ev)
            _save(cid, "assistant", final)
            yield _sse({"type": "done"})
        except Exception as e:
            yield _sse({"type": "error", "message": str(e)[:300]})

    return StreamingResponse(
        gen(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
