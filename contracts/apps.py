from django.apps import AppConfig


class ContractsConfig(AppConfig):
    name = "contracts"
    verbose_name = "Контракты"

    def ready(self) -> None:
        from . import signals
