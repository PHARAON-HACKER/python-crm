from django.contrib.auth.models import Group, Permission
from django.db import transaction

STATISTICS = "advertisements.view_statistics"
ROLES = {
    "Администратор": [
        "auth.view_user",
        "auth.add_user",
        "auth.change_user",
        "auth.view_group",
        "auth.add_group",
        "auth.change_group",
        "auth.view_permission",
    ],
    "Оператор": ["leads.view_lead", "leads.add_lead", "leads.change_lead"],
    "Маркетолог": [
        "products.view_product",
        "products.add_product",
        "products.change_product",
        "advertisements.view_advertisement",
        "advertisements.add_advertisement",
        "advertisements.change_advertisement",
    ],
    "Менеджер": [
        "leads.view_lead",
        "contracts.view_contract",
        "contracts.add_contract",
        "contracts.change_contract",
        "customers.view_customer",
        "customers.add_customer",
        "customers.change_customer",
    ],
}


@transaction.atomic
def create_roles(**_kwargs: object) -> None:
    """Создаём начальные группы, сохраняя ручные изменения при новой миграции."""
    for name, permissions in ROLES.items():
        group, created = Group.objects.get_or_create(name=name)
        if created:
            for permission in [*permissions, STATISTICS]:
                app, code = permission.split(".")
                group.permissions.add(
                    Permission.objects.get(content_type__app_label=app, codename=code)
                )
