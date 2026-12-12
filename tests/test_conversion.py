from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.contrib.auth.models import Group
from django.db import IntegrityError, connections, transaction
from django.test import Client

from contracts.models import Contract
from customers.models import Customer
from leads.models import Lead
from products.models import Product

from .conftest import employee, make_contract

pytestmark = pytest.mark.django_db


def selection(client: Client, lead: Lead) -> str:
    response = client.get(f"/leads/{lead.pk}/convert/")
    form = response.context["form"]
    assert form["lead"].value() == lead.pk and form.fields["lead"].disabled
    assert not form["contract"].value()
    return str(form["selection"].value())


def test_conversion_requires_signed_selection(
    manager: Client, lead: Lead, contract: Contract
) -> None:
    assert manager.get("/customers/new/")["Location"] == "/leads/"
    url = "/customers/new/"
    token = selection(manager, lead)
    assert (
        manager.post(url, {"lead": lead.pk, "contract": contract.pk}).status_code == 403
    )
    data = {"selection": token, "contract": contract.pk}
    assert manager.post(url, {**data, "selection": token + "x"}).status_code == 403
    assert manager.post(f"/leads/{lead.pk+1}/convert/", data).status_code == 403
    assert (
        manager.post(url, {**data, "lead": lead.pk + 1})
        .context["form"]
        .has_error("lead")
    )
    other = Client()
    user = employee("Оператор")
    user.groups.add(Group.objects.get(name="Менеджер"))
    other.force_login(user)
    assert other.post(url, data).status_code == 403
    assert not Customer.objects.exists()


def test_convert_once_update_and_release(
    manager: Client, lead: Lead, contract: Contract
) -> None:
    token = selection(manager, lead)
    data = {"selection": token, "contract": contract.pk}
    response = manager.post("/customers/new/", data)
    active = Customer.objects.get()
    assert active.lead == lead and active.contract == contract
    path = f"/customers/{active.pk}/"
    assert response["Location"] == path
    assert lead.phone in manager.get(path).content.decode()
    assert lead.last_name in manager.get("/customers/").content.decode()
    assert manager.get(f"/leads/{lead.pk}/convert/")["Location"] == path
    assert manager.post("/customers/new/", data).context["form"].errors
    replacement = make_contract(contract.product, "Другой")
    assert (
        manager.get(path + "edit/").context["form"].initial["contract"] == contract.pk
    )
    assert (
        manager.post(path + "edit/", {"lead": lead.pk + 1, "contract": replacement.pk})
        .context["form"]
        .errors
    )
    assert manager.post(path + "edit/", {"contract": replacement.pk}).status_code == 302
    active.refresh_from_db()
    assert active.contract == replacement
    assert active.lead.advertisement_id == lead.advertisement_id


def test_reject_wrong_product_and_used_contract(
    manager: Client, lead: Lead, contract: Contract
) -> None:
    other = Lead.objects.create(
        first_name="Ева",
        last_name="Демо",
        advertisement=lead.advertisement,
        phone="1234567",
        email="demo@example.invalid",
    )
    Customer.objects.create(lead=other, contract=contract)
    product = Product.objects.create(name="Иная", description="Вторая", cost=50)
    wrong = make_contract(product, "Чужая услуга")
    for item in (contract, wrong):
        response = manager.post(
            "/customers/new/",
            {"selection": selection(manager, lead), "contract": item.pk},
        )
        assert response.context["form"].has_error("contract")
    with pytest.raises(IntegrityError), transaction.atomic():
        Customer.objects.create(lead=lead, contract=contract)
    with pytest.raises(IntegrityError), transaction.atomic():
        Customer.objects.create(lead=other, contract=wrong)


@pytest.mark.django_db(transaction=True)
def test_concurrent_conversion_of_same_lead(lead: Lead, contract: Contract) -> None:
    """Разные сессии, потоки и соединения одновременно выбирают разные договоры."""
    user = employee("Менеджер")
    other = make_contract(contract.product, "Параллельный")
    barrier = Barrier(2, timeout=10)

    def submit(item: Contract) -> int:
        try:
            browser = Client()
            browser.force_login(user)
            token = selection(browser, lead)
            barrier.wait()
            response = browser.post(
                "/customers/new/", {"selection": token, "contract": item.pk}
            )
            return response.status_code
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(submit, [contract, other])) == [200, 302]
    assert Customer.objects.get().lead == lead
