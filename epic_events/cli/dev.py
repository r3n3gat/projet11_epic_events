import click
from rich.console import Console

from epic_events.core.auth import require_current_user, ensure_department
from epic_events.domain.models import Department
from epic_events.services.users import get_user_by_email, create_user
from epic_events.services.clients import create_client
from epic_events.services.contracts import create_contract, update_contract
from epic_events.services.events import create_event

console = Console()


@click.group(help="Outils dev (seed de données)")
def dev() -> None:
    pass


@dev.command("seed")
def seed() -> None:
    """Crée des données de démo (idempotent)."""
    cu = require_current_user()
    ensure_department(cu, Department.MANAGEMENT)

    # 1) Users
    def ensure_user(email: str, name: str, dept: Department):
        u = get_user_by_email(email)
        if u:
            return u
        return create_user(email=email, name=name, department=dept, password="ChangeMe42")

    mgmt = ensure_user("admin@example.com", "Admin", Department.MANAGEMENT)
    sales = ensure_user("sales@example.com", "Sally Sales", Department.SALES)
    supp = ensure_user("support@example.com", "Sam Support", Department.SUPPORT)

    # 2) Clients
    c1 = create_client(
        current_user_id=mgmt.id,
        current_department=Department.MANAGEMENT,
        company_name="Acme Corp",
        email="contact@acme.test",
        phone="0600000000",
        sales_contact_email=sales.email,
    )
    c2 = create_client(
        current_user_id=mgmt.id,
        current_department=Department.MANAGEMENT,
        company_name="Globex",
        email="hello@globex.test",
        phone="0600000001",
        sales_contact_email=sales.email,
    )

    # 3) Contrats
    k1 = create_contract(
        current_user_id=mgmt.id,
        current_department=Department.MANAGEMENT,
        client_id=c1.id,
        total_amount=1500,
        amount_due=500,
        sales_contact_email=sales.email,
    )
    update_contract(
        current_user_id=mgmt.id,
        current_department=Department.MANAGEMENT,
        contract_id=k1.id,
        is_signed=True,
    )

    k2 = create_contract(
        current_user_id=mgmt.id,
        current_department=Department.MANAGEMENT,
        client_id=c2.id,
        total_amount=2000,
        amount_due=800,
        sales_contact_email=sales.email,
    )
    update_contract(
        current_user_id=mgmt.id,
        current_department=Department.MANAGEMENT,
        contract_id=k2.id,
        is_signed=True,
    )

    # 4) Event (1 contrat = 1 event)
    try:
        e1 = create_event(
            current_user_id=mgmt.id,
            current_department=Department.MANAGEMENT,
            contract_id=k1.id,
            start=__import__("datetime").datetime(2025, 11, 1, 9, 0),
            end=__import__("datetime").datetime(2025, 11, 1, 12, 0),
            location="Paris",
            notes="Kickoff",
            support_contact_email=supp.email,
        )
        console.print(f":white_check_mark: Event créé id={e1.id} (contrat={k1.id}).")
    except Exception as ex:
        console.print(f":warning: Event non créé (peut exister) : {ex}")

    console.print(":seedling: Seed terminé.")
