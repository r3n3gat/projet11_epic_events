import logging

import click
from rich.console import Console

from epic_events.core.settings import get_settings
from epic_events.core.logging_config import configure_logging
from epic_events.telemetry.sentry import init_sentry

# Sous-commandes
from epic_events.cli.user import user as user_cmd
from epic_events.cli.auth import auth as auth_cmd
from epic_events.cli.client import client as client_cmd
from epic_events.cli.contract import contract as contract_cmd
from epic_events.cli.event import event as event_cmd
from epic_events.cli.dev import dev as dev_cmd

logger = logging.getLogger(__name__)
console = Console()


@click.group(context_settings=dict(help_option_names=["-h", "--help"]))
@click.version_option(package_name="epic_events", prog_name="epic-events")
def cli():
    """EpicEvents - CLI CRM sécurisé."""
    configure_logging()
    settings = get_settings()
    init_sentry(settings.SENTRY_DSN)
    logger.info("EpicEvents CLI démarrée (ENV=%s).", settings.ENV)


@cli.command()
def check():
    """Vérifie le démarrage de l'application."""
    console.print(":white_check_mark: EpicEvents CLI opérationnel", highlight=False)


# Enregistrer les sous-commandes
cli.add_command(user_cmd, name="user")
cli.add_command(auth_cmd, name="auth")
cli.add_command(client_cmd, name="client")
cli.add_command(contract_cmd, name="contract")
cli.add_command(event_cmd, name="event")
cli.add_command(dev_cmd, name="dev")

if __name__ == "__main__":
    cli()
