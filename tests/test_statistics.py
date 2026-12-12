from decimal import Decimal
from io import StringIO
from pathlib import Path
from typing import Any

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import connection
from django.test import Client

from advertisements.models import Advertisement
from advertisements.views import AdvertisementStatisticsView
from contracts.models import Contract
from customers.models import Customer
from leads.models import Lead
from products.models import Product

from .conftest import make_contract


def metrics() -> list[tuple[int, int, Decimal, Decimal | None]]:
    rows = AdvertisementStatisticsView().get_queryset()
    return [
        (row.leads_count, row.customers_count, row.revenue, row.profit) for row in rows
    ]


@pytest.mark.django_db
def test_demo_is_repeatable_and_statistics_are_exact(
    tmp_path: Path, django_assert_num_queries: Any
) -> None:
    assert connection.vendor == "postgresql"
    assert not User.objects.exists()
    output = StringIO()
    call_command("seed_demo", stdout=output)
    before = list(User.objects.values_list("password", flat=True))
    again = StringIO()
    call_command("seed_demo", stdout=again)
    assert "demo_admin" in output.getvalue() and "demo_admin" not in again.getvalue()
    assert before == list(User.objects.values_list("password", flat=True))
    assert [
        model.objects.count()
        for model in (User, Product, Advertisement, Lead, Contract, Customer)
    ] == [4, 3, 3, 4, 4, 3]
    assert len(list(tmp_path.rglob("*.txt"))) == 4
    with django_assert_num_queries(1):
        values = metrics()
    assert values == [(3, 2, 50000, 5), (1, 1, 25000, None), (0, 0, 0, 0)]
    browser = Client()
    browser.force_login(User.objects.get(username="demo_operator"))
    body = browser.get("/ads/statistic/").content.decode()
    assert "затратам: -" in body and "затратам: 5,00" in body


@pytest.mark.django_db
def test_statistics_follow_current_contract(lead: Lead, contract: Contract) -> None:
    customer = Customer.objects.create(lead=lead, contract=contract)
    assert metrics() == [(1, 1, Decimal("350.25"), Decimal("0.88"))]
    customer.delete()
    assert metrics() == [(1, 0, 0, 0)]


@pytest.mark.django_db
def test_equal_contract_values_count_each_link_once(lead: Lead, contract: Contract) -> None:
    """Равные суммы принадлежат разным сделкам, свободная сделка дохода не даёт."""
    Customer.objects.create(lead=lead, contract=contract)
    second_lead = Lead.objects.create(
        first_name="Ася",
        last_name="Демо",
        email="equal@example.invalid",
        phone="+70000000009",
        advertisement=lead.advertisement,
    )
    second = make_contract(contract.product, "Второй договор")
    unused = make_contract(contract.product, "Свободный договор")
    assert len({contract.pk, second.pk, unused.pk}) == 3
    assert set(Contract.objects.values_list("cost", flat=True)) == {Decimal("350.25")}
    active = Customer.objects.create(lead=second_lead, contract=second)
    assert metrics() == [(2, 2, Decimal("700.50"), Decimal("1.75"))]
    active.delete()
    assert metrics() == [(2, 1, Decimal("350.25"), Decimal("0.88"))]
