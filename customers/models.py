from django.core.exceptions import ValidationError
from django.db import models


class Customer(models.Model):
    """Один лид и один контракт могут участвовать только в одной связи."""

    lead = models.OneToOneField(
        "leads.Lead",
        models.PROTECT,
        related_name="customer",
        verbose_name="Потенциальный клиент",
    )
    contract = models.OneToOneField(
        "contracts.Contract",
        models.PROTECT,
        related_name="customer",
        verbose_name="Контракт",
    )

    class Meta:
        verbose_name = "активный клиент"
        verbose_name_plural = "активные клиенты"
        ordering = ["pk"]

    def __str__(self) -> str:
        return f"{self.lead} — {self.contract}"

    def clean(self) -> None:
        """Контракт должен относиться к услуге, которой интересовался клиент."""
        if self.lead_id and self.contract_id:
            if self.lead.advertisement.product_id != self.contract.product_id:
                raise ValidationError({"contract": "Услуга не соответствует кампании."})
