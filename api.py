"""FastAPI backend for CampusPing."""

from typing import Any

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

import db
from extractor import extract_notice_with_gemini
from matching import filter_notices_for_student
from pii_guard import scan_pii

app = FastAPI(title="CampusPing API", version="0.1.0")


class ExtractRequest(BaseModel):
    text: str


class DoneRequest(BaseModel):
    done: bool = True


def extract_bearer_token(authorization: str | None) -> str:
 if not authorization or not authorization.lower().startswith("bearer"):
    raise HTTPException(status_code =401, detail="Missing Bearer Token")
 token = authorization.split(" ",1)[1].strip() 
 if not token:
     raise HTTPException(status_code=401, detail = "Missing Bearer Token")
 return token 



@app.get("/health")
def health() -> dict[str, str]:
    """Simple health check endpoint."""
    return {"status": "ok"}


@app.post("/extract")
def extract_notice(payload: ExtractRequest) -> dict[str, Any]:
    """Scan text for PII and extract structured notice fields via Gemini."""
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Notice text cannot be empty.")

    pii = scan_pii(text)
    if pii["phones"] or pii["rolls"]:
        raise HTTPException(
            status_code=400,
            detail=f"PII detected (phones={pii['phones']}, rolls={pii['rolls']}). Remove personal info first.",
        )

    result = extract_notice_with_gemini(text)
    return result.model_dump()


@app.get("/feed")
def get_feed(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    """Return the personalised notice feed for the authenticated student."""
    token = extract_bearer_token(authorization)
    client = db.get_supabase_client(token)
    user = client.auth.get_user(token).user
    if not user:
        raise HTTPException(status_code=401, detail="Invalid user token.")

    profile = db.get_student_profile(client, user.id)
    if not profile:
        raise HTTPException(status_code=404, detail="Student profile not found.")

    notices = db.list_published_notices(client)
    done_ids = db.get_done_notice_ids(client, user.id)
    feed = filter_notices_for_student(profile, notices)

    return {
        "student": profile["name"],
        "notices": [
            {**notice, "match_reason": reason, "done": notice["id"] in done_ids}
            for notice, reason in feed
        ],
    }


@app.post("/notices/{notice_id}/done")
def set_notice_done(
    notice_id: str,
    payload: DoneRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    """Mark a notice as done or undone for the authenticated student."""
    token = extract_bearer_token(authorization)
    client = db.get_supabase_client(token)
    user = client.auth.get_user(token).user
    if not user:
        raise HTTPException(status_code=401, detail="Invalid user token.")

    db.mark_notice_done(client, user.id, notice_id, done=payload.done)
    return {"notice_id": notice_id, "done": payload.done}
