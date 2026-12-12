from django.contrib.auth.mixins import PermissionRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import DetailView, ListView, UpdateView

from crm.views import ProtectedDeleteView

from .forms import CustomerForm
from .models import Customer


class CustomerListView(PermissionRequiredMixin, ListView):
    """Список активных клиентов."""

    permission_required = "customers.view_customer"
    queryset = Customer.objects.all().select_related("lead__advertisement", "contract")
    context_object_name = "customers"
    template_name = "customers/customers-list.html"


class CustomerDetailView(PermissionRequiredMixin, DetailView):
    """Карточка для чтения."""

    permission_required = "customers.view_customer"
    queryset = Customer.objects.all().select_related("lead__advertisement", "contract")
    template_name = "customers/customers-detail.html"


class CustomerUpdateView(PermissionRequiredMixin, UpdateView):
    """Изменение данных с блокировкой записи на время проверки связей."""

    permission_required = "customers.change_customer"
    queryset = Customer.objects.select_for_update()
    form_class = CustomerForm
    template_name = "customers/customers-edit.html"
    success_url = reverse_lazy("customers:list")


class CustomerDeleteView(ProtectedDeleteView):
    """Подтверждение удаления из списка активных клиентов."""

    permission_required = "customers.delete_customer"
    model = Customer
    template_name = "customers/customers-delete.html"
    success_url = reverse_lazy("customers:list")
