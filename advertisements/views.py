from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, TypedDict

from django.contrib.auth.mixins import PermissionRequiredMixin
from django.db.models import Count, F, QuerySet, Sum
from django.db.models.functions import NullIf, Round
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from crm.views import ProtectedDeleteView

from .forms import AdvertisementForm
from .models import Advertisement

if TYPE_CHECKING:
    from django_stubs_ext import WithAnnotations


class CampaignMetrics(TypedDict):
    """Дополнительные поля строки сводного отчёта."""

    leads_count: int
    customers_count: int
    revenue: Decimal
    profit: Decimal | None


class AdvertisementListView(PermissionRequiredMixin, ListView):
    """Список рекламных кампаний."""

    permission_required = "advertisements.view_advertisement"
    queryset = Advertisement.objects.all().select_related("product")
    context_object_name = "ads"
    template_name = "ads/ads-list.html"


class AdvertisementDetailView(PermissionRequiredMixin, DetailView):
    """Карточка для чтения."""

    permission_required = "advertisements.view_advertisement"
    queryset = Advertisement.objects.all().select_related("product")
    template_name = "ads/ads-detail.html"


class AdvertisementCreateView(PermissionRequiredMixin, CreateView):
    """Добавление записи в список рекламных кампаний."""

    permission_required = "advertisements.add_advertisement"
    form_class = AdvertisementForm
    template_name = "ads/ads-create.html"
    success_url = reverse_lazy("advertisements:list")


class AdvertisementUpdateView(PermissionRequiredMixin, UpdateView):
    """Изменение данных с блокировкой записи на время проверки связей."""

    permission_required = "advertisements.change_advertisement"
    queryset = Advertisement.objects.select_for_update()
    form_class = AdvertisementForm
    template_name = "ads/ads-edit.html"
    success_url = reverse_lazy("advertisements:list")


class AdvertisementDeleteView(ProtectedDeleteView):
    """Подтверждение удаления из списка рекламных кампаний."""

    permission_required = "advertisements.delete_advertisement"
    model = Advertisement
    template_name = "ads/ads-delete.html"
    success_url = reverse_lazy("advertisements:list")


class AdvertisementStatisticsView(PermissionRequiredMixin, ListView):
    """Отдельное право даёт доступ к сводке без доступа к карточкам."""

    permission_required = "advertisements.view_statistics"
    context_object_name = "ads"
    template_name = "ads/ads-statistic.html"

    def get_queryset(self) -> QuerySet[WithAnnotations[Advertisement, CampaignMetrics]]:
        """Одна цепочка связей 1:N → 1:1 → 1:1 без размножения контрактов."""
        return (
            Advertisement.objects.annotate(
                leads_count=Count("leads"),
                customers_count=Count("leads__customer"),
                revenue=Sum("leads__customer__contract__cost", default=0),
            )
            .annotate(
                # Имя profit ожидает шаблон. Считаем отношение дохода к бюджету.
                profit=Round(F("revenue") / NullIf("budget", Decimal(0)), 2),
            )
            .order_by("pk")
        )
