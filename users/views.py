from typing import Any

from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView

from advertisements.models import Advertisement
from customers.models import Customer
from leads.models import Lead
from products.models import Product

from .roles import STATISTICS


class DashboardView(LoginRequiredMixin, TemplateView):
    """Сводные показатели доступны сотрудникам с правом просмотра статистики."""

    template_name = "users/index.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        """Пользователь без роли не получает сводных чисел."""
        context = super().get_context_data(**kwargs)
        if self.request.user.has_perm(STATISTICS):
            context.update(
                products_count=Product.objects.count(),
                advertisements_count=Advertisement.objects.count(),
                leads_count=Lead.objects.count(),
                customers_count=Customer.objects.count(),
            )
        return context
