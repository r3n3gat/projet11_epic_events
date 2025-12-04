import click
from rich.console import Console
from rich.table import Table

from epic_events.core.auth import require_current_user, ensure_department
from epic_events.domain.models import Department
from epic_events.services.contracts import list_contracts, create_contract, update_contract

console = Console()


@click.group(help="Gestion des contrats (list/create/update)")
def contract() -> None:
    pass


@contract.command("list")
@click.option(
    "--signed", type=click.Choice(["yes", "no, ", "all"], case_sensitive=False), default="all"
)
@click.option("--mine", is_flag=True, help="Limiter à mes contrats (uniquement SALES)")
@click.option("--client-id", type=int, default=None, help="Filtrer par client")
def list_cmd(signed: str, mine: bool, client_id: int | None) -> None:
    cu = require_current_user()
    signed_flag = None
    if signed.lower() == "yes":
        signed_flag = True
    elif signed.lower() == "no":
        signed_flag = False

    contracts = list_contracts(
        current_user_id=cu.id,
        current_department=cu.department,
        signed=signed_flag,
        client_id=client_id,
        mine=mine,
    )

    table = Table(show_header=True, header_style="bold")
    table.add_column("ID", justify="right")
    table.add_column("Client", justify="right")
    table.add_column("Sales", justify="right")
    table.add_column("Total")
    table.add_column("Due")
    table.add_column("Signé")

    for c in contracts:
        table.add_row(
            str(c.id),
            str(c.client_id),
            str(c.sales_contact_id or ""),
            str(c.total_amount),
            str(c.amount_due),
            "✅" if c.is_signed else "❌",
        )

    if not contracts:
        console.print(":open_file_folder: Aucun contrat.")
    else:
        console.print(table)


@contract.command("create")
@click.option("--client-id", type=int, prompt=True)
@click.option("--total-amount", type=float, prompt=True)
@click.option("--amount-due", type=float, prompt=True)
@click.option(
    "--sales-contact-email", default=None, help="[MANAGEMENT] Forcer l'assignation commerciale"
)
def create_cmd(
    client_id: int, total_amount: float, amount_due: float, sales_contact_email: str | None
) -> None:
    cu = require_current_user()
    ensure_department(cu, Department.MANAGEMENT, Department.SALES)
    try:
        c = create_contract(
            current_user_id=cu.id,
            current_department=cu.department,
            client_id=client_id,
            total_amount=total_amount,
            amount_due=amount_due,
            sales_contact_email=sales_contact_email,
        )
        console.print(
            f":white_check_mark: Contrat créé id={c.id} "
            f"(client={c.client_id}, total={c.total_amount}, due={c.amount_due})."
        )
    except (PermissionError, ValueError) as e:
        console.print(f":warning: {e}")
        raise SystemExit(1)


@contract.command("update")
@click.argument("contract_id", type=int)
@click.option("--total-amount", type=float, default=None)
@click.option("--amount-due", type=float, default=None)
@click.option("--is-signed", type=bool, default=None)
@click.option("--sales-contact-email", default=None, help="[MANAGEMENT] réassigner le commercial")
def update_cmd(
    contract_id: int,
    total_amount: float | None,
    amount_due: float | None,
    is_signed: bool | None,
    sales_contact_email: str | None,
) -> None:
    cu = require_current_user()
    ensure_department(cu, Department.MANAGEMENT, Department.SALES)
    try:
        c = update_contract(
            current_user_id=cu.id,
            current_department=cu.department,
            contract_id=contract_id,
            total_amount=total_amount,
            amount_due=amount_due,
            is_signed=is_signed,
            sales_contact_email=sales_contact_email,
        )
        status = "oui" if c.is_signed else "non"
        console.print(f":white_check_mark: Contrat mis à jour id={c.id} (signé={status}).")
    except (PermissionError, ValueError) as e:
        console.print(f":warning: {e}")
        raise SystemExit(1)
