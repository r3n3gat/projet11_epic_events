import click
from rich.console import Console

from epic_events.core.auth import require_current_user, ensure_department
from epic_events.domain.models import Department
from epic_events.services.users import create_user, update_user

console = Console()


@click.group(help="Gestion des collaborateurs")
def user() -> None:
    pass


@user.command("create")
@click.option("--email", prompt=True)
@click.option("--name", prompt=True)
@click.option("--department", type=click.Choice([d.name for d in Department]), prompt=True)
@click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
def create(email: str, name: str, department: str, password: str) -> None:
    cu = require_current_user()
    ensure_department(cu, Department.MANAGEMENT)
    from epic_events.services.users import get_user_by_email

    if get_user_by_email(email):
        console.print(f":warning: Un utilisateur avec l'email '{email}' existe déjà")
        raise SystemExit(1)

    u = create_user(
        email=email,
        name=name,
        department=Department[department],
        password=password,
    )
    console.print(
        f":white_check_mark: Utilisateur créé: [bold]{u.email}[/bold] ({u.department.name})"
    )


@user.command("update")
@click.argument("user_id", type=int)
@click.option("--email", default=None)
@click.option("--name", default=None)
@click.option("--department", type=click.Choice([d.name for d in Department]), default=None)
@click.option("--password", default=None, hide_input=True, confirmation_prompt=True)
@click.option(
    "--set-active", "active_flag", flag_value=True, default=None, help="Activer le compte"
)
@click.option("--set-inactive", "active_flag", flag_value=False, help="Désactiver le compte")
def update(
    user_id: int,
    email: str | None,
    name: str | None,
    department: str | None,
    password: str | None,
    active_flag: bool | None,
) -> None:
    cu = require_current_user()
    ensure_department(cu, Department.MANAGEMENT)

    try:
        u = update_user(
            user_id=user_id,
            email=email,
            name=name,
            department=Department[department] if department else None,
            password=password,
            is_active=active_flag,
        )
        console.print(
            f":white_check_mark: Utilisateur mis à jour id={u.id} "
            f"([bold]{u.email}[/bold], dept={u.department.name}, actif={'oui' if u.is_active else 'non'})."
        )
    except ValueError as e:
        console.print(f":warning: {e}")
        raise SystemExit(1)
