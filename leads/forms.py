from django import forms

from advertisements.models import Advertisement

from .models import Lead


class LeadForm(forms.ModelForm):
    """Создание и редактирование лидов."""

    class Meta:
        model = Lead
        fields = (
            "last_name",
            "first_name",
            "middle_name",
            "phone",
            "email",
            "advertisement",
        )

    def clean_advertisement(self) -> Advertisement:
        """Разрешаем сохранить старый источник после завершения кампании."""
        advertisement: Advertisement = self.cleaned_data["advertisement"]
        if advertisement.pk == self.instance.advertisement_id:
            return advertisement
        if self.instance.pk and hasattr(self.instance, "customer"):
            raise forms.ValidationError("Нельзя менять источник активного клиента.")
        if advertisement.status != Advertisement.Status.ACTIVE:
            raise forms.ValidationError("Выберите запущенную рекламную кампанию.")
        return advertisement
