from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from epic_events.api.deps import CurrentUser, get_current_user, require_departments
from epic_events.api.schemas import ClientCreate, ClientOut, ClientUpdate
from epic_events.dal.db import session_scope
from epic_events.domain.models import Client, Department
from epic_events.services.clients import create_client, update_client

router = APIRouter()

@router.get("", response_model=list[ClientOut])
def list_clients(q: Optional[str] = Query(default=None), cu: CurrentUser = Depends(get_current_user)):
    del cu
    with session_scope() as s:
        stmt = select(Client)
        if q:
            stmt = stmt.where(Client.company_name.ilike(f"%{q}%"))
        stmt = stmt.order_by(Client.id.asc())
        return list(s.execute(stmt).scalars().all())

@router.post("", response_model=ClientOut, status_code=status.HTTP_201_CREATED)
def create(payload: ClientCreate, cu: CurrentUser = Depends(require_departments(Department.MANAGEMENT, Department.SALES))):
    try:
        c = create_client(
            current_user_id=cu.id,
            current_department=cu.department,
            company_name=payload.company_name,
            email=payload.email,
            phone=payload.phone,
            sales_contact_email=payload.sales_contact_email,
        )
        return c
    except (PermissionError, ValueError) as ex:
        raise HTTPException(status_code=400, detail=str(ex))

@router.patch("/{client_id}", response_model=ClientOut)
def update(client_id: int, payload: ClientUpdate, cu: CurrentUser = Depends(get_current_user)):
    try:
        c = update_client(
            current_user_id=cu.id,
            current_department=cu.department,
            client_id=client_id,
            company_name=payload.company_name,
            email=payload.email,
            phone=payload.phone,
            sales_contact_email=payload.sales_contact_email,
        )
        return c
    except (PermissionError, ValueError) as ex:
        raise HTTPException(status_code=400, detail=str(ex))
