from sqlalchemy.orm import Session
from sqlalchemy import select, func
from .models import PurchaseRequest, AuditEvent
from .schemas import RequestCreate, RequestUpdate


def serialize_request(item: PurchaseRequest):
    return {
        "id": item.id, "title": item.title, "department": item.department,
        "requester": item.requester, "vendor": item.vendor, "amount": item.amount,
        "currency": item.currency, "priority": item.priority, "status": item.status,
        "purpose": item.purpose,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "updated_at": item.updated_at.isoformat() if item.updated_at else None,
    }

def log_event(db: Session, request_id: int, action: str, actor: str, details: str = ""):
    db.add(AuditEvent(request_id=request_id, action=action, actor=actor, details=details))

def create_request(db: Session, payload: RequestCreate, actor: str = "Claude"):
    item = PurchaseRequest(**payload.model_dump())
    db.add(item)
    db.flush()
    log_event(db, item.id, "Created", actor, f"Created request for {item.currency} {item.amount:,.2f}")
    db.commit(); db.refresh(item)
    return serialize_request(item)

def list_requests(db: Session, status: str | None = None, limit: int = 100):
    stmt = select(PurchaseRequest).order_by(PurchaseRequest.created_at.desc()).limit(min(max(limit, 1), 250))
    if status and status != "All": stmt = stmt.where(PurchaseRequest.status == status)
    return [serialize_request(x) for x in db.scalars(stmt).all()]

def get_request(db: Session, request_id: int):
    item = db.get(PurchaseRequest, request_id)
    return serialize_request(item) if item else None

def update_request(db: Session, request_id: int, payload: RequestUpdate, actor: str = "Dashboard"):
    item = db.get(PurchaseRequest, request_id)
    if not item: return None
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    for key, value in changes.items(): setattr(item, key, value)
    log_event(db, item.id, "Updated", actor, ", ".join(changes.keys()) or "No fields changed")
    db.commit(); db.refresh(item)
    return serialize_request(item)

def decide_request(db: Session, request_id: int, status: str, actor: str, note: str = ""):
    item = db.get(PurchaseRequest, request_id)
    if not item: return None
    if item.status != "Pending":
        raise ValueError(f"Only pending requests can be decided. Current status: {item.status}")
    item.status = status
    log_event(db, item.id, status, actor, note or f"Request {status.lower()}")
    db.commit(); db.refresh(item)
    return serialize_request(item)

def summary(db: Session):
    rows = db.execute(select(PurchaseRequest.status, func.count(PurchaseRequest.id), func.coalesce(func.sum(PurchaseRequest.amount), 0)).group_by(PurchaseRequest.status)).all()
    result = {"total_requests": 0, "total_value": 0.0, "pending_value": 0.0, "approved_value": 0.0, "pending_count": 0, "approved_count": 0, "rejected_count": 0}
    for status, count, amount in rows:
        result["total_requests"] += count
        result["total_value"] += float(amount)
        if status == "Pending": result["pending_count"], result["pending_value"] = count, float(amount)
        if status == "Approved": result["approved_count"], result["approved_value"] = count, float(amount)
        if status == "Rejected": result["rejected_count"] = count
    return result

def audit_log(db: Session, request_id: int | None = None):
    stmt = select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(100)
    if request_id: stmt = stmt.where(AuditEvent.request_id == request_id)
    return [{"id": e.id, "request_id": e.request_id, "action": e.action, "actor": e.actor,
             "details": e.details, "created_at": e.created_at.isoformat()} for e in db.scalars(stmt).all()]
