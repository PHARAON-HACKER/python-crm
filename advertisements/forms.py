from django import forms

from products.models import Product

from .models import Advertisement


class AdvertisementForm(forms.ModelForm):
    """Создание и редактирование рекламных кампаний."""

    class Meta:
        model = Advertisement
        fields = ("name", "product", "channel", "budget", "status")

    def clean_product(self) -> Product:
        """Смена услуги не должна менять историю уже привлечённых лидов."""
        product: Product = self.cleaned_data["product"]
        if self.instance.pk and product.pk != self.instance.product_id:
            if self.instance.leads.exists():
                raise forms.ValidationError(
                    "У кампании с лидами нельзя сменить услугу."
                )
        return product
