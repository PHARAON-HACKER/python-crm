from django.contrib import admin
from django.db.models import Model
from django.http import HttpRequest


class ReadOnlyAdmin(admin.ModelAdmin):
    """Просмотр по праву модели. Изменения проходят через формы CRM."""

    def has_add_permission(self, request: HttpRequest) -> bool:
        """В админке нельзя обойти порядок создания активного клиента."""
        return False

    def has_change_permission(
        self, request: HttpRequest, obj: Model | None = None
    ) -> bool:
        """Редактирование выполняется в профильном приложении."""
        return False

    def has_delete_permission(
        self, request: HttpRequest, obj: Model | None = None
    ) -> bool:
        """В том числе исключаем массовое удаление."""
        return False
