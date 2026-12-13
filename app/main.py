from mcp.server.transport_security import TransportSecuritySettings
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from .database import Base, engine, get_db, SessionLocal
from .schemas import RequestCreate, RequestUpdate, Decision
from .services import create_request, list_requests, get_request, update_request, decide_request, summary, audit_log
from .mcp_server import mcp

BASE_DIR = Path(__file__).resolve().parent.parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)

    # Seed demo records only when the database is empty.
    db = SessionLocal()
    try:
        if not list_requests(db, limit=1):
            samples = [
                RequestCreate(title="Design team laptops", department="Engineering", requester="Aarav Mehta", vendor="Dell Technologies", amount=385000, priority="High", purpose="Refresh 5 developer workstations"),
                RequestCreate(title="Annual design software renewal", department="Design", requester="Mira Shah", vendor="Figma", amount=96000, priority="Medium", purpose="Annual team collaboration plan"),
                RequestCreate(title="Customer research incentives", department="Marketing", requester="Rohan Iyer", vendor="GiftKart", amount=25000, priority="Low", purpose="Participant rewards for 20 interviews"),
            ]
            for sample in samples:
                create_request(db, sample, actor="SpendFlow Demo")
    finally:
        db.close()

    async with mcp.session_manager.run():
        yield


app = FastAPI(title="SpendFlow", version="1.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

app.mount(
    "/mcp",
    mcp.streamable_http_app(
        transport_security=TransportSecuritySettings(
            allowed_hosts=[
                "spendflow-ktze.onrender.com",
                "spendflow-ktze.onrender.com:*",
            ],
            allowed_origins=[
                "https://spendflow-ktze.onrender.com",
            ],
        )
    ),
)

@app.get("/")
def home(): return FileResponse(BASE_DIR / "static" / "index.html")

@app.get("/api/health")
def health(): return {"status": "ok", "service": "SpendFlow", "ai_inside_app": False}

@app.get("/api/requests")
def api_list(status: str = "All", limit: int = 100, db: Session = Depends(get_db)):
    return list_requests(db, status, limit)

@app.post("/api/requests")
def api_create(payload: RequestCreate, db: Session = Depends(get_db)):
    return create_request(db, payload, actor="Dashboard")

@app.get("/api/requests/{request_id}")
def api_get(request_id: int, db: Session = Depends(get_db)):
    item = get_request(db, request_id)
    if not item: raise HTTPException(404, "Request not found")
    return item

@app.patch("/api/requests/{request_id}")
def api_update(request_id: int, payload: RequestUpdate, db: Session = Depends(get_db)):
    item = update_request(db, request_id, payload, actor="Dashboard")
    if not item: raise HTTPException(404, "Request not found")
    return item

@app.post("/api/requests/{request_id}/approve")
def api_approve(request_id: int, payload: Decision, db: Session = Depends(get_db)):
    try: item = decide_request(db, request_id, "Approved", payload.actor, payload.note)
    except ValueError as exc: raise HTTPException(409, str(exc))
    if not item: raise HTTPException(404, "Request not found")
    return item

@app.post("/api/requests/{request_id}/reject")
def api_reject(request_id: int, payload: Decision, db: Session = Depends(get_db)):
    try: item = decide_request(db, request_id, "Rejected", payload.actor, payload.note)
    except ValueError as exc: raise HTTPException(409, str(exc))
    if not item: raise HTTPException(404, "Request not found")
    return item

@app.get("/api/summary")
def api_summary(db: Session = Depends(get_db)): return summary(db)

@app.get("/api/audit")
def api_audit(request_id: int | None = None, db: Session = Depends(get_db)): return audit_log(db, request_id)
