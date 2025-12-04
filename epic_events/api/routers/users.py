from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from epic_events.api.deps import CurrentUser, require_departments
from epic_events.api.schemas import UserCreate, UserOut, UserUpdate
from epic_events.dal.db import session_scope
from epic_events.domain.models import Department, Employee
from epic_events.services.users import create_user
from epic_events.core.security import hash_password

router = APIRouter()

@router.get("", response_model=list[UserOut])
def list_users(cu: CurrentUser = Depends(require_departments(Department.MANAGEMENT))):
    with session_scope() as s:
        stmt = select(Employee).order_by(Employee.id.asc())
        return list(s.execute(stmt).scalars().all())

@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create(payload: UserCreate, cu: CurrentUser = Depends(require_departments(Department.MANAGEMENT))):
    try:
        u = create_user(email=payload.email, name=payload.name,
                        department=payload.department, password=payload.password)
        return u
    except ValueError as ex:
        raise HTTPException(status_code=400, detail=str(ex))

@router.patch("/{user_id}", response_model=UserOut)
def update(user_id: int, payload: UserUpdate, cu: CurrentUser = Depends(require_departments(Department.MANAGEMENT))):
    with session_scope() as s:
        u = s.get(Employee, user_id)
        if not u:
            raise HTTPException(status_code=404, detail="User not found")
        if payload.name is not None:
            u.name = payload.name
        if payload.department is not None:
            u.department = payload.department
        if payload.is_active is not None:
            u.is_active = bool(payload.is_active)
        if payload.password is not None:
            u.password_hash = hash_password(payload.password)
        s.flush()
        s.refresh(u)
        return u
