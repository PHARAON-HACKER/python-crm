from django.contrib.auth.mixins import PermissionRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from crm.views import ProtectedDeleteView

from .forms import ProductForm
from .models import Product


class ProductListView(PermissionRequiredMixin, ListView):
    """Список услуг."""

    permission_required = "products.view_product"
    queryset = Product.objects.all()
    context_object_name = "products"
    template_name = "products/products-list.html"


class ProductDetailView(PermissionRequiredMixin, DetailView):
    """Карточка для чтения."""

    permission_required = "products.view_product"
    queryset = Product.objects.all()
    template_name = "products/products-detail.html"


class ProductCreateView(PermissionRequiredMixin, CreateView):
    """Добавление записи в список услуг."""

    permission_required = "products.add_product"
    form_class = ProductForm
    template_name = "products/products-create.html"
    success_url = reverse_lazy("products:list")


class ProductUpdateView(PermissionRequiredMixin, UpdateView):
    """Изменение данных с блокировкой записи на время проверки связей."""

    permission_required = "products.change_product"
    queryset = Product.objects.select_for_update()
    form_class = ProductForm
    template_name = "products/products-edit.html"
    success_url = reverse_lazy("products:list")


class ProductDeleteView(ProtectedDeleteView):
    """Подтверждение удаления из списка услуг."""

    permission_required = "products.delete_product"
    model = Product
    template_name = "products/products-delete.html"
    success_url = reverse_lazy("products:list")
