from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from epic_events.api.deps import CurrentUser, get_current_user
from epic_events.api.schemas import ContractCreate, ContractOut, ContractUpdate
from epic_events.dal.db import session_scope
from epic_events.domain.models import Contract
from epic_events.services.contracts import create_contract, update_contract

router = APIRouter()

@router.get("", response_model=list[ContractOut])
def list_contracts(
    signed: Optional[bool] = Query(default=None),
    client_id: Optional[int] = Query(default=None),
    cu: CurrentUser = Depends(get_current_user),
):
    del cu
    with session_scope() as s:
        stmt = select(Contract)
        if signed is not None:
            stmt = stmt.where(Contract.is_signed == signed)
        if client_id is not None:
            stmt = stmt.where(Contract.client_id == client_id)
        stmt = stmt.order_by(Contract.id.asc())
        return list(s.execute(stmt).scalars().all())

@router.post("", response_model=ContractOut, status_code=201)
def create(payload: ContractCreate, cu: CurrentUser = Depends(get_current_user)):
    try:
        c = create_contract(
            current_user_id=cu.id,
            current_department=cu.department,
            client_id=payload.client_id,
            total_amount=payload.total_amount,
            amount_due=payload.amount_due,
            sales_contact_email=payload.sales_contact_email,
        )
        return c
    except (PermissionError, ValueError) as ex:
        raise HTTPException(status_code=400, detail=str(ex))

@router.patch("/{contract_id}", response_model=ContractOut)
def update(contract_id: int, payload: ContractUpdate, cu: CurrentUser = Depends(get_current_user)):
    try:
        c = update_contract(
            current_user_id=cu.id,
            current_department=cu.department,
            contract_id=contract_id,
            client_id=payload.client_id,
            total_amount=payload.total_amount,
            amount_due=payload.amount_due,
            is_signed=payload.is_signed,
            sales_contact_email=payload.sales_contact_email,
        )
        return c
    except (PermissionError, ValueError) as ex:
        raise HTTPException(status_code=400, detail=str(ex))
