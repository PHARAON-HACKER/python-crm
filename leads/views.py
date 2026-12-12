from django.contrib.auth.mixins import PermissionRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from crm.views import ProtectedDeleteView

from .forms import LeadForm
from .models import Lead


class LeadListView(PermissionRequiredMixin, ListView):
    """Список лидов."""

    permission_required = "leads.view_lead"
    queryset = Lead.objects.all().select_related("advertisement")
    context_object_name = "leads"
    template_name = "leads/leads-list.html"


class LeadDetailView(PermissionRequiredMixin, DetailView):
    """Карточка для чтения."""

    permission_required = "leads.view_lead"
    queryset = Lead.objects.all().select_related("advertisement")
    template_name = "leads/leads-detail.html"


class LeadCreateView(PermissionRequiredMixin, CreateView):
    """Добавление записи в список лидов."""

    permission_required = "leads.add_lead"
    form_class = LeadForm
    template_name = "leads/leads-create.html"
    success_url = reverse_lazy("leads:list")


class LeadUpdateView(PermissionRequiredMixin, UpdateView):
    """Изменение данных с блокировкой записи на время проверки связей."""

    permission_required = "leads.change_lead"
    queryset = Lead.objects.select_for_update()
    form_class = LeadForm
    template_name = "leads/leads-edit.html"
    success_url = reverse_lazy("leads:list")


class LeadDeleteView(ProtectedDeleteView):
    """Подтверждение удаления из списка лидов."""

    permission_required = "leads.delete_lead"
    model = Lead
    template_name = "leads/leads-delete.html"
    success_url = reverse_lazy("leads:list")
