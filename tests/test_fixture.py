from io import StringIO
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client

from advertisements.models import Advertisement
from contracts.models import Contract
from customers.models import Customer
from leads.models import Lead
from products.models import Product
from users.management.commands.seed_demo import ACCOUNTS


@pytest.mark.django_db
def test_load_fixture_and_prepare_accounts_and_documents(tmp_path: Path) -> None:
    """Проверяем порядок загрузки, документы и сохранение состояния при повторе."""
    users = get_user_model().objects
    with pytest.raises(CommandError, match="loaddata"):
        call_command("seed_demo", "--prepare-fixture", stdout=StringIO())
    assert not users.exists()
    call_command("loaddata", "crm_demo", verbosity=0)
    assert [
        model.objects.count()
        for model in (Product, Advertisement, Lead, Contract, Customer)
    ] == [3, 3, 4, 4, 3]
    assert not users.exists()
    assert not Customer.objects.filter(lead_id=4).exists()
    assert Contract.objects.filter(customer__isnull=True).get().pk == 4
    output = StringIO()
    call_command("seed_demo", "--prepare-fixture", stdout=output)
    passwords = dict(
        line.split()
        for line in output.getvalue().splitlines()
        if line.startswith("demo_")
    )
    assert set(passwords) == set(ACCOUNTS)
    for username, role in ACCOUNTS.items():
        user = users.get(username=username)
        assert user.groups.get().name == role
        assert user.has_perm("advertisements.view_statistics")
        assert user.is_staff == (username == "demo_admin") and not user.is_superuser
        assert user.check_password(passwords[username])
    assert len(list(tmp_path.rglob("*.txt"))) == 4
    for contract in Contract.objects.all():
        assert contract.name in Path(contract.document.path).read_text(encoding="utf-8")
    first = Contract.objects.get(pk=1)
    Path(first.document.path).write_bytes(b"existing")
    Path(Contract.objects.get(pk=2).document.path).unlink()
    repeated = StringIO()
    call_command("seed_demo", "--prepare-fixture", stdout=repeated)
    assert "demo_" not in repeated.getvalue()
    assert len(list(tmp_path.rglob("*.txt"))) == 4
    browser = Client()
    assert browser.login(username="demo_manager", password=passwords["demo_manager"])
    assert b"".join(browser.get(first.document.url)) == b"existing"
