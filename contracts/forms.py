from django import forms

from products.models import Product

from .models import Contract


class ContractForm(forms.ModelForm):
    """Создание и редактирование контрактов."""

    class Meta:
        model = Contract
        fields = (
            "name",
            "product",
            "document",
            "signed_date",
            "start_date",
            "end_date",
            "cost",
        )

        widgets = {
            field: forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
            for field in ("signed_date", "start_date", "end_date")
        }

    def clean_product(self) -> Product:
        """Услуга закреплена за действующей связью с клиентом."""
        product: Product = self.cleaned_data["product"]
        if self.instance.pk and product.pk != self.instance.product_id:
            if hasattr(self.instance, "customer"):
                raise forms.ValidationError("Контракт уже связан с активным клиентом.")
        return product
