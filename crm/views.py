from django import forms
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.http import HttpResponse
from django.views.generic import DeleteView


class ProtectedDeleteView(PermissionRequiredMixin, DeleteView):
    """Общее подтверждение удаления, включая конфликт с параллельной записью."""

    http_method_names = ["get", "head", "post", "options"]

    def form_valid(self, form: forms.Form) -> HttpResponse:
        """Сохраняем страницу подтверждения и объясняем отказ через ошибки формы."""
        try:
            with transaction.atomic():
                return super().form_valid(form)
        except (ProtectedError, IntegrityError):
            form.add_error(
                None, "Удаление невозможно. Запись используется в других разделах."
            )
            return self.form_invalid(form)
