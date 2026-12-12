from django.core.validators import RegexValidator
from django.db import models


class Lead(models.Model):
    """Контакты и источник обращения сохраняются после перевода."""

    last_name = models.CharField("Фамилия", max_length=100)
    first_name = models.CharField("Имя", max_length=100)
    middle_name = models.CharField("Отчество", max_length=100, blank=True)
    phone = models.CharField(
        "Телефон",
        max_length=24,
        validators=[
            RegexValidator(
                r"^\+?(?:[ ()-]*[0-9]){7,15}$", "Введите номер из 7–15 цифр."
            )
        ],
    )
    email = models.EmailField("Email")
    advertisement = models.ForeignKey(
        "advertisements.Advertisement",
        models.PROTECT,
        related_name="leads",
        verbose_name="Рекламная кампания",
    )

    class Meta:
        verbose_name = "потенциальный клиент"
        verbose_name_plural = "потенциальные клиенты"
        ordering = ["pk"]

    def __str__(self) -> str:
        return (
            f"№{self.pk} {self.last_name} {self.first_name} {self.middle_name}".strip()
        )
