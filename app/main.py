from datetime import datetime
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException

from app.db import get_db
from app.models import History, Layout, now
from app.schemas import (
    ActionBody, ErrorRead, HealthRead, HistoryRead, LayoutCreate,
    LayoutList, LayoutRead, Status,
)
from app.states import ActionError, states

app = FastAPI(title="Согласование рекламных материалов", responses={
    403: {"model": ErrorRead},
    404: {"model": ErrorRead},
    409: {"model": ErrorRead},
    422: {"model": ErrorRead},
})
BASE = "/api/v1/layouts"


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, headers=exc.headers, content={
        "error": f"http_{exc.status_code}", "detail": str(exc.detail)
    })


@app.exception_handler(SQLAlchemyError)
async def db_error(request: Request, exc: SQLAlchemyError):
    return JSONResponse(status_code=503, content={
        "error": "database_unavailable", "detail": "База данных недоступна"
    })


@app.exception_handler(ActionError)
async def action_error(request: Request, exc: ActionError):
    return JSONResponse(status_code=exc.status, content={
        "error": exc.error, "detail": exc.detail
    })


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    detail = "; ".join(
        ".".join(str(part) for part in e["loc"]) + ": " + e["msg"]
        for e in exc.errors()
    )
    return JSONResponse(status_code=422, content={"error": "validation_error", "detail": detail})


def load_layout(db, id, lock=False):
    stmt = select(Layout).where(Layout.id == id)
    if lock:
        stmt = stmt.with_for_update()
    layout = db.scalar(stmt)
    if layout is None:
        raise ActionError(404, "not_found", "Макет не найден")
    return layout


def write_history(db, layout, action, old_status, role, actor, comment=None):
    db.add(History(
        layout_id=layout.id, action=action, from_status=old_status,
        to_status=layout.status, actor_role=role, actor=actor, comment=comment,
    ))


@app.post(BASE, response_model=LayoutRead, status_code=201)
def create_layout(
    body: LayoutCreate,
    x_role: str = Header(),
    x_actor: str = Header(min_length=1, max_length=100),
    db: Session = Depends(get_db),
):
    if x_role != "marketer":
        raise ActionError(403, "forbidden", "Создать макет может маркетолог")
    id = uuid4()
    with db.begin():
        layout = Layout(id=id, number="M-" + id.hex[:16].upper(), **body.model_dump())
        db.add(layout)
        db.flush()
        write_history(db, layout, "create", None, x_role, x_actor)
    return layout


@app.get(BASE, response_model=LayoutList)
def list_layouts(
    status: list[Status] | None = Query(default=None),
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    campaign: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(Layout)
    if status:
        stmt = stmt.where(Layout.status.in_(status))
    if created_from:
        stmt = stmt.where(Layout.created_at >= created_from)
    if created_to:
        stmt = stmt.where(Layout.created_at <= created_to)
    if campaign is not None:
        stmt = stmt.where(Layout.campaign == campaign)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = db.scalars(stmt.order_by(Layout.created_at.desc(), Layout.id).limit(limit).offset(offset)).all()
    return {"items": items, "total": total}


@app.get(BASE + "/{id}", response_model=LayoutRead)
def get_layout(id: UUID, db: Session = Depends(get_db)):
    return load_layout(db, id)


@app.get(BASE + "/{id}/actions", response_model=list[str])
def available_actions(id: UUID, x_role: str = Header(), db: Session = Depends(get_db)):
    layout = load_layout(db, id)
    return [action for action, role in states[layout.status]().actions.items() if role == x_role]


@app.post(BASE + "/{id}/actions/{action}", response_model=LayoutRead)
def execute_action(
    id: UUID, action: str, body: ActionBody,
    x_role: str = Header(),
    x_actor: str = Header(min_length=1, max_length=100),
    db: Session = Depends(get_db),
):
    with db.begin():
        layout = load_layout(db, id, lock=True)
        old_status = layout.status
        states[old_status]().execute(layout, action, x_role, body)
        layout.updated_at = now()
        write_history(db, layout, action, old_status, x_role, x_actor, body.comment)
    return layout


@app.get(BASE + "/{id}/history", response_model=list[HistoryRead])
def history(id: UUID, db: Session = Depends(get_db)):
    load_layout(db, id)
    return db.scalars(
        select(History).where(History.layout_id == id).order_by(History.id)
    ).all()


@app.get("/health", response_model=HealthRead, responses={503: {"model": ErrorRead}})
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "db": "ok"}
