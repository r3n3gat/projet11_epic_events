# epic_events/services/clients.py
from __future__ import annotations

from typing import Optional

from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError

from epic_events.dal.db import session_scope
from epic_events.domain.models import Client


def list_clients(q: Optional[str] = None) -> list[Client]:
    """
    Retourne la liste des clients, éventuellement filtrée par une recherche
    case-insensitive sur company_name ou email.

    Tolère q=None (ou vide) sans planter.
    """
    q = (q or "").strip()
    with session_scope() as s:
        stmt = select(Client)
        if q:
            pattern = f"%{q.lower()}%"
            stmt = stmt.where(
                func.lower(Client.company_name).like(pattern)
                | func.lower(Client.email).like(pattern)
            )
        return s.execute(stmt).scalars().all()


def get_client(client_id: int) -> Optional[Client]:
    """Retourne un client par id, ou None s'il n'existe pas."""
    with session_scope() as s:
        return s.get(Client, client_id)


def create_client(
    *,
    company_name: str,
    email: str,
    phone: Optional[str] = None,
) -> Client:
    """
    Crée un client. Si l'email est déjà pris (index unique), remonte ValueError.
    """
    with session_scope() as s:
        client = Client(company_name=company_name, email=email, phone=phone)
        s.add(client)
        try:
            s.flush()  # force l'INSERT pour capter une éventuelle contrainte unique
        except IntegrityError as exc:
            # On normalise en ValueError afin que l'API/CLI transforme en 409 proprement
            raise ValueError("Un client avec cet email existe déjà.") from exc
        s.refresh(client)
        return client


def update_client(
    client_id: int,
    *,
    company_name: Optional[str] = None,
    email: Optional[str] = None,
    phone: Optional[str] = None,
) -> Client:
    """
    Met à jour les champs fournis du client. Lève LookupError si introuvable.
    Lève ValueError si l'email viole l'unicité.
    """
    with session_scope() as s:
        client = s.get(Client, client_id)
        if not client:
            raise LookupError(f"Client id={client_id} introuvable.")

        if company_name is not None:
            client.company_name = company_name
        if email is not None:
            client.email = email
        if phone is not None:
            client.phone = phone

        try:
            s.flush()
        except IntegrityError as exc:
            raise ValueError("Un client avec cet email existe déjà.") from exc

        s.refresh(client)
        return client
