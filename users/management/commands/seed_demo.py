from datetime import date
from secrets import token_urlsafe
from typing import Any

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction

from advertisements.models import Advertisement
from contracts.models import Contract
from customers.models import Customer
from leads.models import Lead
from products.models import Product

ACCOUNTS = {
    "demo_admin": "Администратор",
    "demo_operator": "Оператор",
    "demo_marketer": "Маркетолог",
    "demo_manager": "Менеджер",
}


def create_accounts() -> list[str]:
    """Выводим пароли только для новых аккаунтов и не меняем чужие роли."""
    credentials = []
    for username, role in ACCOUNTS.items():
        email = f"{username}@example.invalid"
        existing = get_user_model().objects.filter(username=username).first()
        if existing:
            if existing.email != email:
                raise CommandError(f"Имя {username} занято другой учётной записью.")
            continue
        password = token_urlsafe(20)
        user = get_user_model().objects.create_user(
            username=username,
            email=email,
            password=password,
            is_staff=role == "Администратор",
        )
        user.groups.add(Group.objects.get(name=role))
        credentials.append(f"{username} {password}")
    return credentials


def create_campaigns() -> list[Advertisement]:
    """Кампании с продажами, без бюджета и без заявок."""
    campaigns = []
    for service, campaign, budget, status in (
        ("Аудит", "Поиск", 10000, "active"),
        ("Поддержка", "Рекомендации", 0, "active"),
        ("Обучение", "Архив", 8000, "finished"),
    ):
        product, _ = Product.objects.get_or_create(
            name=f"Демо · {service}",
            defaults={"description": f"{service} для учебного магазина", "cost": 25000},
        )
        advertisement, _ = Advertisement.objects.get_or_create(
            name=f"Демо · {campaign}",
            defaults={
                "product": product,
                "channel": campaign,
                "budget": budget,
                "status": status,
            },
        )
        campaigns.append(advertisement)
    return campaigns


def create_sales(campaigns: list[Advertisement]) -> None:
    """Два равных платежа в первой кампании и свободный контракт для перевода."""
    for number, (last_name, first_name, campaign) in enumerate(
        (
            ("Примерова", "Анна", 0),
            ("Тестов", "Иван", 0),
            ("Учебная", "Вера", 1),
            ("Макетов", "Лев", 0),
        ),
        start=1,
    ):
        advertisement = campaigns[campaign]
        lead, _ = Lead.objects.get_or_create(
            email=f"demo{number}@example.invalid",
            defaults={
                "first_name": first_name,
                "last_name": last_name,
                "phone": f"+7000000000{number}",
                "advertisement": advertisement,
            },
        )
        contract, _ = Contract.objects.get_or_create(
            name=f"Демо · Договор {number}",
            defaults={
                "product": advertisement.product,
                "cost": 25000,
                "signed_date": date(2026, 1, 1),
                "start_date": date(2026, 1, 1),
                "end_date": date(2026, 12, 31),
                "document": ContentFile(
                    f"Вымышленный учебный договор №{number}".encode(), name="demo.txt"
                ),
            },
        )
        if number <= 3:
            Customer.objects.get_or_create(lead=lead, defaults={"contract": contract})


def prepare_fixture_files() -> None:
    """Восстанавливаем только учебные файлы по ссылкам из crm_demo.json."""
    documents = {
        f"contracts/skillbox-demo-{number}.txt": f"Демо · Договор {number}"
        for number in range(1, 5)
    }
    loaded = dict(
        Contract.objects.filter(document__in=documents).values_list("document", "name")
    )
    if loaded != documents:
        raise CommandError(
            "Сначала загрузите фикстуру командой manage.py loaddata crm_demo."
        )
    for path, name in documents.items():
        if not default_storage.exists(path):
            content = f"{name}\nУчебный документ. Все сведения вымышлены.\n"
            default_storage.save(path, ContentFile(content.encode("utf-8")))


class Command(BaseCommand):
    """Демонстрационное наполнение только по явной команде."""

    help = "Добавить учебные данные и показать пароли только новых пользователей."

    def add_arguments(self, parser: CommandParser) -> None:
        """После loaddata данные CRM уже существуют."""
        parser.add_argument(
            "--prepare-fixture",
            action="store_true",
            help="После loaddata crm_demo создать только файлы и демо-пользователей.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        """Печатаем данные для входа после успешной фиксации транзакции."""
        with transaction.atomic():
            credentials = create_accounts()
            if options["prepare_fixture"]:
                prepare_fixture_files()
            else:
                create_sales(create_campaigns())
        for line in credentials:
            self.stdout.write(line)
        self.stdout.write("Демонстрационные данные готовы.")
