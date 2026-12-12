from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from .files import document_path, validate_document


class Contract(models.Model):
    """Контракт в CRM."""

    previous_document: str = ""
    name = models.CharField("Название", max_length=160, unique=True)
    product = models.ForeignKey(
        "products.Product",
        models.PROTECT,
        related_name="contracts",
        verbose_name="Услуга",
    )
    document = models.FileField(
        "Документ",
        upload_to=document_path,
        validators=[validate_document],
        help_text="PDF, DOCX или TXT в UTF-8, до 10 МиБ.",
    )
    signed_date = models.DateField("Дата заключения")
    start_date = models.DateField("Начало действия")
    end_date = models.DateField("Окончание действия")
    cost = models.DecimalField(
        "Сумма контракта",
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        verbose_name = "контракт"
        verbose_name_plural = "контракты"
        ordering = ["pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cost__gte=0), name="contracts_cost_nonnegative"
            ),
            models.CheckConstraint(
                condition=models.Q(end_date__gte=models.F("start_date")),
                name="contracts_valid_period",
            ),
        ]

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        """Показываем ошибку рядом с конечной датой ещё до записи в БД."""
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "Срок не может закончиться до начала."})
