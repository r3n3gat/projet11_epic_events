import json
from rich.console import Console
import click

from epic_events.core.auth import TOKEN_DIR, TOKEN_FILE
from epic_events.core.security import create_access_token
from epic_events.services.users import check_credentials

console = Console()


@click.group(help="Authentification (login/logout)")
def auth() -> None:
    pass


@auth.command("login")
@click.option("--email", prompt=True)
@click.option("--password", prompt=True, hide_input=True)
def login(email: str, password: str) -> None:
    """Vérifie les identifiants et stocke un JWT localement (~/.epic_events/token.json)."""
    user = check_credentials(email, password)
    if not user:
        console.print(":x: Identifiants invalides ou compte inactif.")
        raise SystemExit(1)

    token = create_access_token(
        subject=str(user.id),
        extra={"email": user.email, "department": user.department.name},
    )
    TOKEN_DIR.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text(json.dumps({"access_token": token}), encoding="utf-8")
    console.print(
        f":white_check_mark: Connecté en tant que [bold]{user.email}[/bold]. Token enregistré dans {TOKEN_FILE}"
    )


@auth.command("logout")
def logout() -> None:
    """Supprime le token JWT local."""
    if TOKEN_FILE.exists():
        TOKEN_FILE.unlink()
        console.print(":white_check_mark: Déconnecté (token supprimé).")
    else:
        console.print(":warning: Aucun token trouvé.")
