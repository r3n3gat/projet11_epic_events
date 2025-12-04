from __future__ import annotations

import os
import sys
from pathlib import Path
from logging.config import fileConfig
import importlib

from alembic import context
from sqlalchemy import engine_from_config, pool

# Alembic config & logging
config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Tente d'importer le package; si non dispo, ajoute la racine projet au sys.path puis réessaye
try:
    base_module = importlib.import_module("epic_events.domain.base")
    _ = importlib.import_module("epic_events.domain.models")  # side-effect: enregistre les tables
except ModuleNotFoundError:
    BASE_DIR = Path(__file__).resolve().parent.parent  # dossier qui contient 'epic_events/'
    if str(BASE_DIR) not in sys.path:
        sys.path.insert(0, str(BASE_DIR))
    base_module = importlib.import_module("epic_events.domain.base")
    _ = importlib.import_module("epic_events.domain.models")

Base = base_module.Base
target_metadata = Base.metadata


def get_url() -> str:
    return os.getenv("DATABASE_URL", config.get_main_option("sqlalchemy.url"))


def run_migrations_offline() -> None:
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    configuration = config.get_section(config.config_ini_section) or {}
    configuration["sqlalchemy.url"] = get_url()

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
        future=True,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
