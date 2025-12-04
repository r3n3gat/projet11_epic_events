import click
from rich.console import Console
from rich.table import Table

from epic_events.core.auth import require_current_user, ensure_department
from epic_events.domain.models import Department
from epic_events.services.events import list_events, create_event, update_event

console = Console()

_DATETIME_FMT = "%Y-%m-%d %H:%M"


@click.group(help="Gestion des événements (list/create/update)")
def event() -> None:
    pass


@event.command("list")
@click.option(
    "--mine", is_flag=True, help="Mes événements (Sales: mes contrats / Support: mes assignations)"
)
@click.option("--contract-id", type=int, default=None, help="Filtrer par contrat")
def list_cmd(mine: bool, contract_id: int | None) -> None:
    cu = require_current_user()
    events = list_events(
        current_user_id=cu.id,
        current_department=cu.department,
        contract_id=contract_id,
        mine=mine,
    )

    table = Table(show_header=True, header_style="bold")
    table.add_column("ID", justify="right")
    table.add_column("Contrat", justify="right")
    table.add_column("Support", justify="right")
    table.add_column("Début")
    table.add_column("Fin")
    table.add_column("Lieu")
    table.add_column("Notes")

    for e in events:
        table.add_row(
            str(e.id),
            str(e.contract_id),
            str(e.support_contact_id or ""),
            getattr(e.start_date, "strftime", lambda *_: str(e.start_date))(_DATETIME_FMT),
            getattr(e.end_date, "strftime", lambda *_: str(e.end_date))(_DATETIME_FMT),
            e.location or "",
            (e.notes or "")[:60],
        )

    if not events:
        console.print(":open_file_folder: Aucun événement.")
    else:
        console.print(table)


@event.command("create")
@click.option("--contract-id", type=int, prompt=True)
@click.option(
    "--start", type=click.DateTime(formats=[_DATETIME_FMT]), prompt="Début (YYYY-MM-DD HH:MM)"
)
@click.option(
    "--end", type=click.DateTime(formats=[_DATETIME_FMT]), prompt="Fin (YYYY-MM-DD HH:MM)"
)
@click.option("--location", default=None)
@click.option("--notes", default=None)
@click.option(
    "--support-email", default=None, help="[MANAGEMENT] assigner un technicien de support par email"
)
def create_cmd(
    contract_id: int,
    start,
    end,
    location: str | None,
    notes: str | None,
    support_email: str | None,
) -> None:
    cu = require_current_user()
    # SUPPORT interdit, MANAGEMENT/SALES autorisés
    ensure_department(cu, Department.MANAGEMENT, Department.SALES)
    try:
        e = create_event(
            current_user_id=cu.id,
            current_department=cu.department,
            contract_id=contract_id,
            start=start,
            end=end,
            location=location,
            notes=notes,
            support_contact_email=support_email,
        )
        console.print(
            f":white_check_mark: Événement créé id={e.id} (contrat={e.contract_id}, "
            f"{e.start_date.strftime(_DATETIME_FMT)} → {e.end_date.strftime(_DATETIME_FMT)})."
        )
    except (PermissionError, ValueError) as ex:
        console.print(f":warning: {ex}")
        raise SystemExit(1)


@event.command("update")
@click.argument("event_id", type=int)
@click.option(
    "--contract-id",
    type=int,
    default=None,
    help="[MANAGEMENT] changer le contrat (doit être signé)",
)
@click.option("--start", type=click.DateTime(formats=[_DATETIME_FMT]), default=None)
@click.option("--end", type=click.DateTime(formats=[_DATETIME_FMT]), default=None)
@click.option("--location", default=None)
@click.option("--notes", default=None)
@click.option("--support-email", default=None, help="[MANAGEMENT] réassigner le support")
def update_cmd(
    event_id: int,
    contract_id: int | None,
    start,
    end,
    location: str | None,
    notes: str | None,
    support_email: str | None,
) -> None:
    cu = require_current_user()
    # SALES: limité; SUPPORT: limité; MANAGEMENT: tout
    try:
        e = update_event(
            current_user_id=cu.id,
            current_department=cu.department,
            event_id=event_id,
            contract_id=contract_id,
            start=start,
            end=end,
            location=location,
            notes=notes,
            support_contact_email=support_email,
        )
        console.print(
            f":white_check_mark: Événement mis à jour id={e.id} (contrat={e.contract_id}, "
            f"{e.start_date.strftime(_DATETIME_FMT)} → {e.end_date.strftime(_DATETIME_FMT)})."
        )
    except (PermissionError, ValueError) as ex:
        console.print(f":warning: {ex}")
        raise SystemExit(1)
