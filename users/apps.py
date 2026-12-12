from django.apps import AppConfig
from django.db.models.signals import post_migrate


class UsersConfig(AppConfig):
    name = "users"
    verbose_name = "Сотрудники"

    def ready(self) -> None:
        from .roles import create_roles

        post_migrate.connect(create_roles, sender=self)
