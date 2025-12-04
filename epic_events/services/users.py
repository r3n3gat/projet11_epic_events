from __future__ import annotations

from typing import Optional
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from epic_events.dal.db import session_scope
from epic_events.domain.models import Employee, Department
from epic_events.core.security import hash_password, verify_password


def get_user_by_id(user_id: int) -> Optional[Employee]:
    with session_scope() as s:
        return s.get(Employee, user_id)


def get_user_by_email(email: str) -> Optional[Employee]:
    with session_scope() as s:
        return s.execute(select(Employee).where(Employee.email == email)).scalar_one_or_none()


def create_user(
    *,
    email: str,
    name: str,
    department: Department,
    password: str,
    is_active: bool = True,
) -> Employee:
    pwd_hash = hash_password(password)
    user = Employee(
        email=email,
        name=name,
        department=department,
        password_hash=pwd_hash,
        is_active=is_active,
    )
    with session_scope() as s:
        s.add(user)
        try:
            s.flush()
        except IntegrityError as e:
            raise ValueError(f"Un utilisateur avec l'email '{email}' existe déjà") from e
        s.refresh(user)
        return user


def update_user(
    *,
    user_id: int,
    email: Optional[str] = None,
    name: Optional[str] = None,
    department: Optional[Department] = None,
    password: Optional[str] = None,
    is_active: Optional[bool] = None,
) -> Employee:
    with session_scope() as s:
        user = s.get(Employee, user_id)
        if not user:
            raise ValueError(f"Utilisateur id={user_id} introuvable.")

        if email is not None:
            user.email = email
        if name is not None:
            user.name = name
        if department is not None:
            user.department = department
        if password is not None:
            user.password_hash = hash_password(password)
        if is_active is not None:
            user.is_active = bool(is_active)

        try:
            s.flush()
        except IntegrityError as e:
            raise ValueError(f"Un utilisateur avec l'email '{email}' existe déjà") from e

        s.refresh(user)
        return user


def check_credentials(email: str, password: str) -> Optional[Employee]:
    user = get_user_by_email(email)
    if not user or not user.is_active:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user
