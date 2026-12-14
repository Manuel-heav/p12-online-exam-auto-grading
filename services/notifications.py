"""Reusable in-app notification component, fed by result events."""
from fastapi import Depends, FastAPI
from pydantic import BaseModel, Field

from shared.core import connect, current_user, require_internal, utc_now

app = FastAPI(title="P12 Notifications", version="1.0.0")


class Notice(BaseModel):
    user_id: int
    title: str = Field(min_length=1)
    message: str = Field(min_length=1)


@app.on_event("startup")
def startup():
    with connect("notifications") as db:
        db.execute("CREATE TABLE IF NOT EXISTS notices (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, title TEXT NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL, read INTEGER NOT NULL DEFAULT 0)")


@app.post("/internal/notify", status_code=201)
def notify(data: Notice, _=Depends(require_internal)):
    with connect("notifications") as db:
        cursor = db.execute("INSERT INTO notices(user_id,title,message,created_at) VALUES(?,?,?,?)",
                            (data.user_id, data.title, data.message, utc_now().isoformat()))
        return {"id": cursor.lastrowid}


@app.get("/notifications")
def list_notifications(user=Depends(current_user)):
    with connect("notifications") as db:
        rows = db.execute("SELECT * FROM notices WHERE user_id=? ORDER BY id DESC LIMIT 50", (user["id"],)).fetchall()
    return [dict(row) for row in rows]


@app.post("/notifications/{notice_id}/read")
def read_notification(notice_id: int, user=Depends(current_user)):
    with connect("notifications") as db:
        changed = db.execute("UPDATE notices SET read=1 WHERE id=? AND user_id=?", (notice_id, user["id"])).rowcount
    return {"updated": bool(changed)}
