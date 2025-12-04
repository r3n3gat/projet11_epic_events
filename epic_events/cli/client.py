import click
from rich.console import Console
from rich.table import Table

from epic_events.core.auth import require_current_user, ensure_department
from epic_events.domain.models import Department
from epic_events.services.clients import list_clients, create_client, update_client


console = Console()


@click.group(help="Gestion des clients (list/create/update)")
def client() -> None:
    pass


@client.command("list")
@click.option("--q", help="Filtre texte (company_name/email)")
@click.option("--mine", is_flag=True, help="Limiter à mes clients (uniquement SALES)")
def list_cmd(q: str | None, mine: bool) -> None:
    cu = require_current_user()
    clients = list_clients(
        current_user_id=cu.id,
        current_department=cu.department,
        query=q,
        mine=mine,
    )

    table = Table(show_header=True, header_style="bold")
    table.add_column("ID", justify="right")
    table.add_column("Société")
    table.add_column("Email")
    table.add_column("Téléphone")
    table.add_column("Commercial")

    for c in clients:
        sales_info = "-"
        if c.sales_contact_id:
            # si la relation n'est pas chargée, on évite l'accès attribut si None
            sales_info = getattr(
                getattr(c, "sales_contact", None), "email", f"id={c.sales_contact_id}"
            )
        table.add_row(str(c.id), c.company_name, c.email or "", c.phone or "", sales_info)

    if not clients:
        console.print(":open_file_folder: Aucun client.")
    else:
        console.print(table)


@client.command("create")
@click.option("--company-name", prompt="Nom de la société")
@click.option("--email", default=None)
@click.option("--phone", default=None)
@click.option(
    "--sales-contact-email", default=None, help="[MANAGEMENT] Email du commercial assigné"
)
def create_cmd(
    company_name: str, email: str | None, phone: str | None, sales_contact_email: str | None
) -> None:
    cu = require_current_user()
    ensure_department(cu, Department.MANAGEMENT, Department.SALES)
    # SUPPORT interdit, MANAGEMENT/SALES autorisés
    if cu.department == Department.SUPPORT:
        console.print(":no_entry: Le support ne peut pas créer de client.")
        raise SystemExit(1)

    try:
        client = create_client(
            current_user_id=cu.id,
            current_department=cu.department,
            company_name=company_name,
            email=email,
            phone=phone,
            sales_contact_email=sales_contact_email,
        )
        console.print(
            f":white_check_mark: Client créé [bold]{client.company_name}[/bold] (id={client.id})."
        )
    except (PermissionError, ValueError) as e:
        console.print(f":warning: {e}")
        raise SystemExit(1)


@client.command("update")
@click.argument("client_id", type=int)
@click.option("--company-name", default=None)
@click.option("--email", default=None)
@click.option("--phone", default=None)
@click.option("--sales-contact-email", default=None, help="[MANAGEMENT] Réassigner le commercial")
def update_cmd(
    client_id: int,
    company_name: str | None,
    email: str | None,
    phone: str | None,
    sales_contact_email: str | None,
) -> None:
    cu = require_current_user()
    try:
        client = update_client(
            current_user_id=cu.id,
            current_department=cu.department,
            client_id=client_id,
            company_name=company_name,
            email=email,
            phone=phone,
            sales_contact_email=sales_contact_email,
        )
        console.print(
            f":white_check_mark: Client mis à jour [bold]{client.company_name}[/bold] (id={client.id})."
        )
    except (PermissionError, ValueError) as e:
        console.print(f":warning: {e}")
        raise SystemExit(1)
