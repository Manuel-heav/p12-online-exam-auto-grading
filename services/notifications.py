"""Reusable in-app notification component, fed by result events."""
from fastapi import Depends, FastAPI
from pydantic import BaseModel, Field

from shared.core import connect, current_user, require_internal, utc_now

app = FastAPI(title="P12 Notifications", version="1.0.0")


class Notice(BaseModel):
    event_key: str = Field(min_length=1)
    user_id: int
    title: str = Field(min_length=1)
    message: str = Field(min_length=1)


class ReadStatus(BaseModel):
    updated: bool = Field(description="Whether the notice belongs to the signed-in user and is now read.")


@app.on_event("startup")
def startup():
    with connect("notifications") as db:
        db.execute("CREATE TABLE IF NOT EXISTS notices (id INTEGER PRIMARY KEY, event_key TEXT UNIQUE, user_id INTEGER NOT NULL, title TEXT NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL, read INTEGER NOT NULL DEFAULT 0)")
        if "event_key" not in {row[1] for row in db.execute("PRAGMA table_info(notices)")}:
            db.execute("ALTER TABLE notices ADD COLUMN event_key TEXT")
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS notices_event_key ON notices(event_key)")


@app.post("/internal/notify", status_code=201)
def notify(data: Notice, _=Depends(require_internal)):
    with connect("notifications") as db:
        db.execute("INSERT OR IGNORE INTO notices(event_key,user_id,title,message,created_at) VALUES(?,?,?,?,?)",
                   (data.event_key, data.user_id, data.title, data.message, utc_now().isoformat()))
        row = db.execute("SELECT id FROM notices WHERE event_key=?", (data.event_key,)).fetchone()
        return {"id": row["id"]}


@app.get("/notifications")
def list_notifications(user=Depends(current_user)):
    with connect("notifications") as db:
        rows = db.execute("SELECT * FROM notices WHERE user_id=? ORDER BY id DESC LIMIT 50", (user["id"],)).fetchall()
    return [dict(row) for row in rows]


@app.post("/notifications/{notice_id}/read", response_model=ReadStatus)
def read_notification(notice_id: int, user=Depends(current_user)):
    with connect("notifications") as db:
        changed = db.execute("UPDATE notices SET read=1 WHERE id=? AND user_id=?", (notice_id, user["id"])).rowcount
    return {"updated": bool(changed)}
