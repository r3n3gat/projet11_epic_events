from __future__ import annotations

from decimal import Decimal
from typing import Optional

from sqlalchemy import select

from epic_events.dal.db import session_scope
from epic_events.domain.models import Contract, Client, Department
from epic_events.services.users import get_user_by_email


def list_contracts(
    *,
    current_user_id: int,
    current_department: Department,
    signed: Optional[bool] = None,
    client_id: Optional[int] = None,
    mine: bool = False,
) -> list[Contract]:
    with session_scope() as s:
        stmt = select(Contract)
        if signed is not None:
            stmt = stmt.where(Contract.is_signed.is_(signed))
        if client_id is not None:
            stmt = stmt.where(Contract.client_id == client_id)
        if mine and current_department == Department.SALES:
            stmt = stmt.where(Contract.sales_contact_id == current_user_id)
        stmt = stmt.order_by(Contract.created_at.desc(), Contract.id.desc())
        return list(s.execute(stmt).scalars().all())


def _as_decimal(value: float | Decimal | str) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def create_contract(
    *,
    current_user_id: int,
    current_department: Department,
    client_id: int,
    total_amount: float | Decimal,
    amount_due: float | Decimal,
    sales_contact_email: Optional[str] = None,
) -> Contract:
    if current_department == Department.SUPPORT:
        raise PermissionError("Le support ne peut pas créer de contrat.")

    total = _as_decimal(total_amount)
    due = _as_decimal(amount_due)
    if total < 0 or due < 0 or due > total:
        raise ValueError("Montants invalides (attendus: total>=0, due>=0, due<=total).")

    with session_scope() as s:
        client = s.get(Client, client_id)
        if not client:
            raise ValueError(f"Client id={client_id} introuvable.")

        sales_contact_id: Optional[int] = None
        if current_department == Department.SALES:
            # SALES : uniquement pour ses clients
            if client.sales_contact_id is not None and client.sales_contact_id != current_user_id:
                raise PermissionError("Vous ne pouvez créer un contrat que pour vos clients.")
            sales_contact_id = current_user_id
        elif current_department == Department.MANAGEMENT:
            if sales_contact_email:
                emp = get_user_by_email(sales_contact_email)
                if not emp:
                    raise ValueError(f"Aucun collaborateur avec l'email '{sales_contact_email}'.")
                sales_contact_id = emp.id
            else:
                sales_contact_id = client.sales_contact_id

        contract = Contract(
            client_id=client.id,
            sales_contact_id=sales_contact_id,
            total_amount=total,
            amount_due=due,
            is_signed=False,
        )
        s.add(contract)
        s.flush()
        s.refresh(contract)
        return contract


def update_contract(
    *,
    current_user_id: int,
    current_department: Department,
    contract_id: int,
    # nouveau: on tolère un changement de client (relationnel)
    client_id: Optional[int] = None,
    total_amount: Optional[float | Decimal] = None,
    amount_due: Optional[float | Decimal] = None,
    is_signed: Optional[bool] = None,
    sales_contact_email: Optional[str] = None,  # management only
) -> Contract:
    if current_department == Department.SUPPORT:
        raise PermissionError("Le support ne peut pas modifier un contrat.")

    with session_scope() as s:
        contract = s.get(Contract, contract_id)
        if not contract:
            raise ValueError(f"Contrat id={contract_id} introuvable.")

        # SALES : ne modifie que ses contrats
        if current_department == Department.SALES and contract.sales_contact_id not in (
            None,
            current_user_id,
        ):
            raise PermissionError("Vous ne pouvez modifier que vos contrats.")

        # (optionnel) réassignation du client : MANAGEMENT uniquement
        if client_id is not None and client_id != contract.client_id:
            if current_department != Department.MANAGEMENT:
                raise PermissionError("Seul MANAGEMENT peut changer le client d'un contrat.")
            new_client = s.get(Client, client_id)
            if not new_client:
                raise ValueError(f"Client id={client_id} introuvable.")
            contract.client_id = new_client.id

        if total_amount is not None:
            contract.total_amount = _as_decimal(total_amount)
        if amount_due is not None:
            contract.amount_due = _as_decimal(amount_due)
        if (
            contract.total_amount < 0
            or contract.amount_due < 0
            or contract.amount_due > contract.total_amount
        ):
            raise ValueError("Montants invalides (attendus: total>=0, due>=0, due<=total).")

        if is_signed is not None:
            contract.is_signed = bool(is_signed)

        if current_department == Department.MANAGEMENT and sales_contact_email is not None:
            emp = get_user_by_email(sales_contact_email)
            if not emp:
                raise ValueError(f"Aucun collaborateur avec l'email '{sales_contact_email}'.")
            contract.sales_contact_id = emp.id

        s.flush()
        s.refresh(contract)
        return contract
