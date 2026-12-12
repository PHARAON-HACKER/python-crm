from django.contrib.auth.mixins import PermissionRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from crm.views import ProtectedDeleteView

from .forms import ContractForm
from .models import Contract


class ContractListView(PermissionRequiredMixin, ListView):
    """Список контрактов."""

    permission_required = "contracts.view_contract"
    queryset = Contract.objects.all().select_related("product")
    context_object_name = "contracts"
    template_name = "contracts/contracts-list.html"


class ContractDetailView(PermissionRequiredMixin, DetailView):
    """Карточка для чтения."""

    permission_required = "contracts.view_contract"
    queryset = Contract.objects.all().select_related("product")
    template_name = "contracts/contracts-detail.html"


class ContractCreateView(PermissionRequiredMixin, CreateView):
    """Добавление записи в список контрактов."""

    permission_required = "contracts.add_contract"
    form_class = ContractForm
    template_name = "contracts/contracts-create.html"
    success_url = reverse_lazy("contracts:list")


class ContractUpdateView(PermissionRequiredMixin, UpdateView):
    """Изменение данных с блокировкой записи на время проверки связей."""

    permission_required = "contracts.change_contract"
    queryset = Contract.objects.select_for_update()
    form_class = ContractForm
    template_name = "contracts/contracts-edit.html"
    success_url = reverse_lazy("contracts:list")


class ContractDeleteView(ProtectedDeleteView):
    """Подтверждение удаления из списка контрактов."""

    permission_required = "contracts.delete_contract"
    model = Contract
    template_name = "contracts/contracts-delete.html"
    success_url = reverse_lazy("contracts:list")
