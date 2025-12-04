import os
import pathlib
import pytest

# DB dédiée aux tests (fichier local)
TEST_DB = "sqlite:///./test_events.db"
os.environ["DATABASE_URL"] = TEST_DB

from epic_events.dal.db import Engine  # noqa: E402
from epic_events.domain.base import Base  # noqa: E402
from epic_events.domain.models import Department  # noqa: E402
from epic_events.services.users import create_user  # noqa: E402
from epic_events.services.clients import create_client  # noqa: E402
from epic_events.services.contracts import create_contract, update_contract  # noqa: E402
from epic_events.services.events import create_event, update_event, list_events  # noqa: E402


def setup_module(module):
    # Si un vieux fichier existe (peu probable avant creation), essaye de le retirer
    db_path = pathlib.Path("test_events.db")
    if db_path.exists():
        try:
            Engine.dispose()
        except Exception:
            pass
        try:
            db_path.unlink()
        except Exception:
            pass

    # (re)crée le schéma
    Base.metadata.create_all(bind=Engine)


def teardown_module(module):
    # Fermer toutes les connexions SQLite avant suppression du fichier (Windows)
    try:
        Engine.dispose()
    finally:
        db_path = pathlib.Path("test_events.db")
        if db_path.exists():
            try:
                db_path.unlink()
            except Exception:
                # Sur certains runners Windows, un petit délai peut être nécessaire.
                # Ici on ignore si encore verrouillé (les tests sont déjà passés).
                pass


def _bootstrap_data():
    mgmt = create_user(
        email="admin@test.local", name="Admin", department=Department.MANAGEMENT, password="x"
    )
    sales = create_user(
        email="sales@test.local", name="Sales", department=Department.SALES, password="x"
    )
    supp = create_user(
        email="support@test.local", name="Support", department=Department.SUPPORT, password="x"
    )

    c1 = create_client(
        current_user_id=mgmt.id,
        current_department=Department.MANAGEMENT,
        company_name="Acme",
        email="a@a",
        phone=None,
        sales_contact_email=sales.email,
    )
    c2 = create_client(
        current_user_id=mgmt.id,
        current_department=Department.MANAGEMENT,
        company_name="Globex",
        email="g@g",
        phone=None,
        sales_contact_email=sales.email,
    )

    k1 = create_contract(
        current_user_id=mgmt.id,
        current_department=Department.MANAGEMENT,
        client_id=c1.id,
        total_amount=1000,
        amount_due=400,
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
        total_amount=800,
        amount_due=200,
        sales_contact_email=sales.email,
    )
    update_contract(
        current_user_id=mgmt.id,
        current_department=Department.MANAGEMENT,
        contract_id=k2.id,
        is_signed=True,
    )

    return mgmt, sales, supp, k1, k2


def test_one_contract_one_event_and_permissions():
    mgmt, sales, supp, k1, k2 = _bootstrap_data()

    # 1) Sales peut créer un event pour son contrat signé
    e1 = create_event(
        current_user_id=sales.id,
        current_department=Department.SALES,
        contract_id=k1.id,
        start=__import__("datetime").datetime(2025, 11, 1, 9, 0),
        end=__import__("datetime").datetime(2025, 11, 1, 10, 0),
        location="Paris",
        notes="Kickoff",
    )
    assert e1.id is not None

    # 2) Impossible de créer un deuxième event sur le même contrat
    with pytest.raises(ValueError):
        create_event(
            current_user_id=sales.id,
            current_department=Department.SALES,
            contract_id=k1.id,
            start=__import__("datetime").datetime(2025, 11, 1, 11, 0),
            end=__import__("datetime").datetime(2025, 11, 1, 12, 0),
        )

    # 3) Support ne peut pas créer
    with pytest.raises(PermissionError):
        create_event(
            current_user_id=supp.id,
            current_department=Department.SUPPORT,
            contract_id=k2.id,
            start=__import__("datetime").datetime(2025, 11, 2, 9, 0),
            end=__import__("datetime").datetime(2025, 11, 2, 10, 0),
        )

    # 4) Management peut réassigner le support
    e1 = update_event(
        current_user_id=mgmt.id,
        current_department=Department.MANAGEMENT,
        event_id=e1.id,
        support_contact_email=supp.email,
    )
    assert e1.support_contact_id is not None

    # 5) Management peut changer le contrat vers un autre signé SANS event
    e1 = update_event(
        current_user_id=mgmt.id,
        current_department=Department.MANAGEMENT,
        event_id=e1.id,
        contract_id=k2.id,
    )
    assert e1.contract_id == k2.id

    # 6) On ne peut pas assigner un event à un contrat qui a déjà un event
    e_k1 = create_event(
        current_user_id=sales.id,
        current_department=Department.SALES,
        contract_id=k1.id,
        start=__import__("datetime").datetime(2025, 11, 3, 9, 0),
        end=__import__("datetime").datetime(2025, 11, 3, 10, 0),
    )
    assert e_k1.id is not None  # évite F841

    with pytest.raises(ValueError):
        update_event(
            current_user_id=mgmt.id,
            current_department=Department.MANAGEMENT,
            event_id=e1.id,
            contract_id=k1.id,
        )

    # 7) list_events fonctionne
    all_events = list_events(current_user_id=mgmt.id, current_department=Department.MANAGEMENT)
    assert len(all_events) >= 2
