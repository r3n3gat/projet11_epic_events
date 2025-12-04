from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from epic_events.api.deps import CurrentUser, get_current_user, require_departments
from epic_events.api.schemas import EventCreate, EventOut, EventUpdate
from epic_events.domain.models import Department
from epic_events.services.events import create_event, list_events, update_event

router = APIRouter()

@router.get("", response_model=list[EventOut])
def list_events_api(
    mine: bool = Query(default=False),
    contract_id: Optional[int] = Query(default=None),
    cu: CurrentUser = Depends(get_current_user),
):
    return list_events(
        current_user_id=cu.id,
        current_department=cu.department,
        contract_id=contract_id,
        mine=mine,
    )

@router.post("", response_model=EventOut, status_code=201)
def create(payload: EventCreate, cu: CurrentUser = Depends(require_departments(Department.MANAGEMENT, Department.SALES))):
    try:
        e = create_event(
            current_user_id=cu.id,
            current_department=cu.department,
            contract_id=payload.contract_id,
            start=payload.start,
            end=payload.end,
            location=payload.location,
            notes=payload.notes,
            support_contact_email=payload.support_email,
        )
        return e
    except (PermissionError, ValueError) as ex:
        raise HTTPException(status_code=400, detail=str(ex))

@router.patch("/{event_id}", response_model=EventOut)
def update(event_id: int, payload: EventUpdate, cu: CurrentUser = Depends(get_current_user)):
    try:
        e = update_event(
            current_user_id=cu.id,
            current_department=cu.department,
            event_id=event_id,
            contract_id=payload.contract_id,
            start=payload.start,
            end=payload.end,
            location=payload.location,
            notes=payload.notes,
            support_contact_email=payload.support_email,
        )
        return e
    except (PermissionError, ValueError) as ex:
        raise HTTPException(status_code=400, detail=str(ex))
