from pathlib import Path
from typing import Any

import pytest
from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client

from advertisements.models import Advertisement
from contracts.models import Contract
from leads.models import Lead
from products.models import Product


@pytest.fixture(autouse=True)
def isolated_files(settings: Any, tmp_path: Path) -> None:
    settings.MEDIA_ROOT = tmp_path
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


def employee(role: str) -> User:
    user = User.objects.create_user(username=role)
    user.groups.add(Group.objects.get(name=role))
    return user


@pytest.fixture
def manager(client: Client, db: None) -> Client:
    client.force_login(employee("Менеджер"))
    return client


@pytest.fixture
def product(db: None) -> Product:
    return Product.objects.create(name="Внедрение", description="Описание", cost=100)


@pytest.fixture
def campaign(product: Product) -> Advertisement:
    return Advertisement.objects.create(
        name="Старт", product=product, channel="Поиск", budget=400, status="active"
    )


@pytest.fixture
def lead(campaign: Advertisement) -> Lead:
    return Lead.objects.create(
        last_name="Тестов",
        first_name="Иван",
        email="test@example.invalid",
        phone="+70000000000",
        advertisement=campaign,
    )


def contract_data(product: Product, name: str = "Оферта") -> dict[str, Any]:
    return {
        "name": name,
        "product": product.pk,
        "signed_date": "2026-01-01",
        "start_date": "2026-01-10",
        "end_date": "2027-01-09",
        "cost": "350.25",
    }


def make_contract(product: Product, name: str) -> Contract:
    return Contract.objects.create(
        **{**contract_data(product, name), "product": product},
        document=SimpleUploadedFile("file.txt", b"private"),
    )


@pytest.fixture
def contract(product: Product) -> Contract:
    return make_contract(product, "Оферта")
