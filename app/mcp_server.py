from mcp.server.fastmcp import FastMCP
from .database import SessionLocal
from .schemas import RequestCreate, RequestUpdate
from .services import create_request, list_requests, get_request, update_request, decide_request, summary
from mcp.server.transport_security import TransportSecuritySettings

mcp = FastMCP(
    "SpendFlow Procurement",
    stateless_http=True,
    json_response=True,
    transport_security=TransportSecuritySettings(
        allowed_hosts=[
            "spendflow-ktze.onrender.com",
            "spendflow-ktze.onrender.com:*",
        ],
        allowed_origins=[
            "https://spendflow-ktze.onrender.com",
        ],
    ),
)

@mcp.tool()
def create_purchase_request(title: str, amount: float, department: str = "General", vendor: str = "Not specified", requester: str = "Claude user", currency: str = "INR", priority: str = "Medium", purpose: str = "") -> dict:
    """Create a real purchase request in SpendFlow. Amount must be positive. Use this when a user asks to record or submit a purchase."""
    if priority not in {"Low", "Medium", "High", "Urgent"}: return {"ok": False, "error": "Priority must be Low, Medium, High, or Urgent."}
    db = SessionLocal()
    try:
        data = RequestCreate(title=title, amount=amount, department=department, vendor=vendor, requester=requester, currency=currency, priority=priority, purpose=purpose)
        return {"ok": True, "request": create_request(db, data, actor="Claude via MCP")}
    except Exception as exc:
        db.rollback(); return {"ok": False, "error": str(exc)}
    finally: db.close()

@mcp.tool()
def list_purchase_requests(status: str = "All", limit: int = 50) -> dict:
    """List purchase requests, optionally filtered by Pending, Approved, Rejected, or Changes Requested."""
    db = SessionLocal()
    try: return {"requests": list_requests(db, status, limit)}
    finally: db.close()

@mcp.tool()
def get_purchase_request(request_id: int) -> dict:
    """Get the complete details of one purchase request by its numeric ID."""
    db = SessionLocal()
    try:
        item = get_request(db, request_id)
        return {"request": item} if item else {"error": f"Request {request_id} not found"}
    finally: db.close()

@mcp.tool()
def update_purchase_request(request_id: int, title: str | None = None, amount: float | None = None, department: str | None = None, vendor: str | None = None, priority: str | None = None, purpose: str | None = None) -> dict:
    """Edit an existing purchase request. Only supplied fields are changed."""
    db = SessionLocal()
    try:
        data = RequestUpdate(title=title, amount=amount, department=department, vendor=vendor, priority=priority, purpose=purpose)
        item = update_request(db, request_id, data, actor="Claude via MCP")
        return {"request": item} if item else {"error": f"Request {request_id} not found"}
    except Exception as exc:
        db.rollback(); return {"error": str(exc)}
    finally: db.close()

@mcp.tool()
def approve_purchase_request(request_id: int, approver: str = "Finance Manager", note: str = "") -> dict:
    """Approve a pending purchase request. This changes its real status and writes an audit event."""
    db = SessionLocal()
    try:
        item = decide_request(db, request_id, "Approved", approver, note)
        return {"request": item} if item else {"error": f"Request {request_id} not found"}
    except Exception as exc:
        db.rollback(); return {"error": str(exc)}
    finally: db.close()

@mcp.tool()
def reject_purchase_request(request_id: int, approver: str = "Finance Manager", reason: str = "") -> dict:
    """Reject a pending purchase request and record the reason in the audit trail."""
    db = SessionLocal()
    try:
        item = decide_request(db, request_id, "Rejected", approver, reason)
        return {"request": item} if item else {"error": f"Request {request_id} not found"}
    except Exception as exc:
        db.rollback(); return {"error": str(exc)}
    finally: db.close()

@mcp.tool()
def get_spending_summary() -> dict:
    """Return totals and counts for pending, approved, and rejected spend."""
    db = SessionLocal()
    try: return summary(db)
    finally: db.close()
