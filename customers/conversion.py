from django.contrib.auth.mixins import PermissionRequiredMixin
from django.core import signing
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from leads.models import Lead

from .forms import ConversionForm
from .models import Customer


class LeadConversionView(PermissionRequiredMixin, View):
    """Из списка выбирают лида, готовая форма отправляется на /customers/new/."""

    permission_required = ("leads.view_lead", "customers.add_customer")
    template_name = "customers/customers-create.html"
    salt = "customers.conversion"

    def get(self, request: HttpRequest, pk: int | None = None) -> HttpResponse:
        """Без идентификатора кнопка создания возвращает к списку лидов."""
        if pk is None:
            return redirect("leads:list")
        lead = get_object_or_404(Lead, pk=pk)
        if hasattr(lead, "customer"):
            return redirect("customers:detail", pk=lead.customer.pk)
        selection = signing.dumps([request.user.pk, pk], salt=self.salt)
        form = ConversionForm(
            instance=Customer(lead=lead), initial={"selection": selection}
        )
        return render(request, self.template_name, {"form": form})

    @transaction.atomic
    def post(self, request: HttpRequest, pk: int | None = None) -> HttpResponse:
        """Блокируем лида до проверки уникальности и сохранения контракта."""
        try:
            user_id, lead_id = signing.loads(
                request.POST.get("selection", ""), salt=self.salt, max_age=3600
            )
        except signing.BadSignature as error:
            raise PermissionDenied from error
        if user_id != request.user.pk or (pk is not None and lead_id != pk):
            raise PermissionDenied
        lead = get_object_or_404(Lead.objects.select_for_update(), pk=lead_id)
        form = ConversionForm(request.POST, instance=Customer(lead=lead))
        if form.is_valid():
            try:
                with transaction.atomic():
                    customer = form.save()
            except IntegrityError:
                form.add_error(None, "Лид или контракт уже связан с активным клиентом.")
            else:
                return redirect("customers:detail", pk=customer.pk)
        return render(request, self.template_name, {"form": form})
