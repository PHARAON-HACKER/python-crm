from django.core.validators import MinValueValidator
from django.db import models


class Product(models.Model):
    """Услуга в CRM."""

    name = models.CharField("Название", max_length=160, unique=True)
    description = models.TextField("Описание")
    cost = models.DecimalField(
        "Стоимость", max_digits=14, decimal_places=2, validators=[MinValueValidator(0)]
    )

    class Meta:
        verbose_name = "услуга"
        verbose_name_plural = "услуги"
        ordering = ["pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cost__gte=0), name="products_cost_nonnegative"
            ),
        ]

    def __str__(self) -> str:
        return self.name
