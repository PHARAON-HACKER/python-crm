from django import forms

from .models import Product


class ProductForm(forms.ModelForm):
    """Создание и редактирование услуг."""

    class Meta:
        model = Product
        fields = ("name", "description", "cost")
