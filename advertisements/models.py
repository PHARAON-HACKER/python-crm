from django.core.validators import MinValueValidator
from django.db import models


class Advertisement(models.Model):
    """Рекламная кампания в CRM."""

    name = models.CharField("Название", max_length=160, unique=True)

    class Status(models.TextChoices):
        """Состояние рекламной кампании."""

        DRAFT = "draft", "Черновик"
        ACTIVE = "active", "Запущена"
        FINISHED = "finished", "Завершена"

    product = models.ForeignKey(
        "products.Product",
        models.PROTECT,
        related_name="advertisements",
        verbose_name="Услуга",
    )
    channel = models.CharField("Канал продвижения", max_length=120)
    status = models.CharField("Статус", max_length=10, choices=Status.choices)
    budget = models.DecimalField(
        "Рекламный бюджет",
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        verbose_name = "рекламная кампания"
        verbose_name_plural = "рекламные кампании"
        ordering = ["pk"]
        permissions = [("view_statistics", "Просмотр статистики кампаний")]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(budget__gte=0),
                name="advertisements_budget_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["draft", "active", "finished"]),
                name="advertisements_valid_status",
            ),
        ]

    def __str__(self) -> str:
        return self.name
