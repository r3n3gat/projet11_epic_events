from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from epic_events.dal.db import session_scope
from epic_events.domain.models import Event, Contract, Department
from epic_events.services.users import get_user_by_email


def list_events(
    *,
    current_user_id: int,
    current_department: Department,
    contract_id: Optional[int] = None,
    mine: bool = False,
) -> list[Event]:
    with session_scope() as s:
        stmt = select(Event).options(joinedload(Event.contract))

        if contract_id is not None:
            stmt = stmt.where(Event.contract_id == contract_id)

        if mine:
            if current_department == Department.SALES:
                stmt = stmt.join(Contract).where(Contract.sales_contact_id == current_user_id)
            elif current_department == Department.SUPPORT:
                stmt = stmt.where(Event.support_contact_id == current_user_id)

        stmt = stmt.order_by(Event.start_date.asc(), Event.id.asc())
        return list(s.execute(stmt).scalars().all())


def _validate_dates(start: datetime, end: datetime) -> None:
    if end < start:
        raise ValueError("La date de fin doit être >= date de début.")


def create_event(
    *,
    current_user_id: int,
    current_department: Department,
    contract_id: int,
    start: datetime,
    end: datetime,
    location: Optional[str] = None,
    notes: Optional[str] = None,
    support_contact_email: Optional[str] = None,
) -> Event:
    if current_department == Department.SUPPORT:
        raise PermissionError("Le support ne peut pas créer d'événement.")

    _validate_dates(start, end)

    with session_scope() as s:
        contract = s.get(Contract, contract_id)
        if not contract:
            raise ValueError(f"Contrat id={contract_id} introuvable.")
        if not bool(contract.is_signed):
            raise PermissionError("Impossible de créer un événement sur un contrat non signé.")

        existing = s.execute(
            select(Event).where(Event.contract_id == contract_id)
        ).scalar_one_or_none()
        if existing:
            raise ValueError(
                f"Un événement existe déjà pour le contrat id={contract_id} "
                f"(event id={existing.id})."
            )

        support_contact_id: Optional[int] = None
        if current_department == Department.SALES:
            if (
                contract.sales_contact_id is not None
                and contract.sales_contact_id != current_user_id
            ):
                raise PermissionError("Vous ne pouvez créer un événement que pour vos contrats.")
        elif current_department == Department.MANAGEMENT and support_contact_email:
            emp = get_user_by_email(support_contact_email)
            if not emp:
                raise ValueError(f"Aucun collaborateur avec l'email '{support_contact_email}'.")
            support_contact_id = emp.id

        ev = Event(
            contract_id=contract.id,
            support_contact_id=support_contact_id,
            start_date=start,
            end_date=end,
            location=location,
            notes=notes,
        )
        s.add(ev)
        s.flush()
        s.refresh(ev)
        return ev


def update_event(
    *,
    current_user_id: int,
    current_department: Department,
    event_id: int,
    contract_id: Optional[int] = None,
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
    location: Optional[str] = None,
    notes: Optional[str] = None,
    support_contact_email: Optional[str] = None,
) -> Event:
    with session_scope() as s:
        ev = s.get(Event, event_id)
        if not ev:
            raise ValueError(f"Événement id={event_id} introuvable.")

        contract = s.get(Contract, ev.contract_id)
        if not contract:
            raise ValueError("Contrat lié à l'événement introuvable.")

        if current_department == Department.SALES:
            if contract.sales_contact_id not in (None, current_user_id):
                raise PermissionError("Vous ne pouvez modifier que les événements de vos contrats.")
            if support_contact_email is not None or contract_id is not None:
                raise PermissionError(
                    "Vous ne pouvez pas modifier l'assignation support ni le contrat."
                )
        elif current_department == Department.SUPPORT:
            if ev.support_contact_id != current_user_id:
                raise PermissionError("Vous ne pouvez modifier que vos événements assignés.")
            if support_contact_email is not None or contract_id is not None:
                raise PermissionError(
                    "Vous ne pouvez pas modifier les relations (contrat/support)."
                )

        if contract_id is not None and current_department == Department.MANAGEMENT:
            new_contract = s.get(Contract, contract_id)
            if not new_contract:
                raise ValueError(f"Nouveau contrat id={contract_id} introuvable.")
            if not bool(new_contract.is_signed):
                raise PermissionError("Impossible d'assigner un contrat non signé.")
            exists = s.execute(
                select(Event).where(Event.contract_id == new_contract.id, Event.id != ev.id)
            ).scalar_one_or_none()
            if exists:
                raise ValueError(
                    "Le contrat id={cid} possède déjà l'événement id={eid} "
                    "(1 contrat = 1 événement).".format(cid=new_contract.id, eid=exists.id)
                )
            ev.contract_id = new_contract.id

        if support_contact_email is not None and current_department == Department.MANAGEMENT:
            emp = get_user_by_email(support_contact_email)
            if not emp:
                raise ValueError(f"Aucun collaborateur avec l'email '{support_contact_email}'.")
            ev.support_contact_id = emp.id

        if start is not None:
            ev.start_date = start
        if end is not None:
            ev.end_date = end
        if start is not None or end is not None:
            _validate_dates(ev.start_date, ev.end_date)

        if location is not None:
            ev.location = location
        if notes is not None:
            ev.notes = notes

        s.flush()
        s.refresh(ev)
        return ev
