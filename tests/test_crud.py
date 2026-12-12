from decimal import Decimal
from typing import Any

import pytest
from django.contrib.auth.models import Permission
from django.db import IntegrityError, transaction
from django.test import Client

from advertisements.models import Advertisement
from contracts.models import Contract
from customers.models import Customer
from leads.models import Lead
from products.models import Product

from .conftest import employee

pytestmark = pytest.mark.django_db


def test_product_campaign_and_lead_lifecycle(client: Client) -> None:
    marketer = employee("Маркетолог")
    marketer.user_permissions.add(
        *Permission.objects.filter(
            codename__in=["delete_product", "delete_advertisement"]
        )
    )
    client.force_login(marketer)
    assert not client.get("/products/new/").context["form"].initial
    data: dict[str, Any] = {"name": "Сайт", "cost": "-0.01", "description": "Дизайн"}
    assert client.post("/products/new/", data).context["form"].has_error("cost")
    data["cost"] = "5000.50"
    assert client.post("/products/new/", data)["Location"] == "/products/"
    product = Product.objects.get()
    product_url = f"/products/{product.pk}/"
    assert product.name in client.get("/products/").content.decode()
    assert "Дизайн" in client.get(product_url).content.decode()
    assert client.get(product_url + "edit/").context["form"].initial["cost"] == Decimal(
        "5000.50"
    )
    assert (
        client.post(product_url + "edit/", {**data, "cost": "1000"}).status_code == 302
    )
    product.refresh_from_db()
    assert product.cost == 1000
    campaign_data = {
        "name": "Реклама",
        "product": product.pk,
        "channel": "Сеть",
        "budget": 0,
        "status": "draft",
    }
    assert client.post("/ads/new/", campaign_data)["Location"] == "/ads/"
    campaign = Advertisement.objects.get()
    ad_url = f"/ads/{campaign.pk}/"
    assert "Реклама" in client.get(ad_url).content.decode()
    assert campaign.name in client.get("/ads/").content.decode()
    assert client.get(ad_url + "edit/").context["form"].initial["status"] == "draft"
    operator = employee("Оператор")
    operator.user_permissions.add(Permission.objects.get(codename="delete_lead"))
    client.force_login(operator)
    lead_data = {
        "last_name": "Тест",
        "first_name": "Лев",
        "phone": "1234567",
        "email": "a@example.invalid",
        "advertisement": campaign.pk,
    }
    assert (
        client.post("/leads/new/", lead_data).context["form"].has_error("advertisement")
    )
    client.force_login(marketer)
    assert (
        client.post(ad_url + "edit/", {**campaign_data, "status": "active"}).status_code
        == 302
    )
    client.force_login(operator)
    assert client.post("/leads/new/", lead_data)["Location"] == "/leads/"
    lead = Lead.objects.get()
    lead_url = f"/leads/{lead.pk}/"
    assert lead.phone in client.get(lead_url).content.decode()
    assert lead.last_name in client.get("/leads/").content.decode()
    assert (
        client.get(lead_url + "edit/").context["form"].initial["advertisement"]
        == campaign.pk
    )
    client.force_login(marketer)
    assert (
        client.post(
            ad_url + "edit/", {**campaign_data, "status": "finished"}
        ).status_code
        == 302
    )
    for root in (ad_url, product_url):
        assert "используется" in client.post(root + "delete/").content.decode()
    client.force_login(operator)
    assert (
        client.post(lead_url + "edit/", {**lead_data, "phone": "12345678"}).status_code
        == 302
    )
    lead.refresh_from_db()
    assert lead.phone == "12345678"
    assert client.post(lead_url + "delete/").status_code == 302
    client.force_login(marketer)
    assert client.post(ad_url + "delete/").status_code == 302
    assert client.post(product_url + "delete/").status_code == 302
    assert not Product.objects.exists()


def test_protected_links_and_customer_removal(
    client: Client, lead: Lead, contract: Contract
) -> None:
    active = Customer.objects.create(lead=lead, contract=contract)
    user = employee("Менеджер")
    user.user_permissions.add(
        *Permission.objects.filter(
            codename__in=["delete_lead", "delete_contract", "delete_customer"]
        )
    )
    client.force_login(user)
    for path in (f"/leads/{lead.pk}/", f"/contracts/{contract.pk}/"):
        assert "используется" in client.post(path + "delete/").content.decode()
    assert client.post(f"/customers/{active.pk}/delete/").status_code == 302
    assert not Customer.objects.exists()
    assert Lead.objects.exists() and Contract.objects.exists()


def test_database_constraints(campaign: Advertisement, contract: Contract) -> None:
    for queryset, changes in (
        (Product.objects.all(), {"cost": -1}),
        (Advertisement.objects.all(), {"budget": -1}),
        (Contract.objects.all(), {"cost": -1}),
        (Contract.objects.all(), {"end_date": "2000-01-01"}),
    ):
        with pytest.raises(IntegrityError), transaction.atomic():
            queryset.update(**changes)
    campaign.refresh_from_db()
    contract.refresh_from_db()
    assert campaign.budget == 400 and contract.end_date >= contract.start_date


def test_campaign_status_transitions(client: Client, campaign: Advertisement) -> None:
    client.force_login(employee("Маркетолог"))
    data = {
        "name": "Сезон",
        "product": campaign.product_id,
        "budget": 0,
        "channel": "Почта",
    }
    edit = f"/ads/{campaign.pk}/edit/"
    assert (
        client.post("/ads/new/", {**data, "status": "finished"})
        .context["form"]
        .has_error("status")
    )
    assert (
        client.post(edit, {**data, "status": "draft"})
        .context["form"]
        .has_error("status")
    )
    for status in ("finished", "active"):
        assert client.post(edit, {**data, "status": status}).status_code == 302
        campaign.refresh_from_db()
        assert campaign.status == status


@pytest.mark.django_db(transaction=True)
def test_conversion_preserves_attribution(
    client: Client, lead: Lead, contract: Contract
) -> None:
    active = Customer.objects.create(lead=lead, contract=contract)
    original = lead.advertisement
    other = Product.objects.create(name="Вторая", description="Услуга", cost=1)
    campaign = Advertisement.objects.create(
        name="Новая", product=other, channel="Сайт", budget=10, status="active"
    )
    client.force_login(employee("Маркетолог"))
    response = client.post(
        f"/ads/{original.pk}/edit/",
        {
            "name": original.name,
            "channel": original.channel,
            "budget": 1,
            "status": "active",
            "product": other.pk,
        },
    )
    assert response.context["form"].has_error("product")
    client.force_login(employee("Оператор"))
    response = client.post(
        f"/leads/{lead.pk}/edit/",
        {
            "first_name": lead.first_name,
            "last_name": lead.last_name,
            "phone": lead.phone,
            "email": lead.email,
            "advertisement": campaign.pk,
        },
    )
    assert response.context["form"].has_error("advertisement")
    client.force_login(employee("Менеджер"))
    response = client.post(f"/customers/{active.pk}/edit/", {"contract": 0})
    assert response.context["form"].has_error("contract")
    active.refresh_from_db()
    assert (
        active.lead.advertisement.product_id
        == active.contract.product_id
        == original.product_id
    )
