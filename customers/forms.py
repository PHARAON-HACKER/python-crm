from typing import Any

from django import forms
from django.db.models import Q

from contracts.models import Contract
from leads.models import Lead

from .models import Customer


class CustomerForm(forms.ModelForm):
    """Фиксируем лида и предлагаем свободные контракты по нужной услуге."""

    class Meta:
        model = Customer
        fields = ("lead", "contract")

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        lead = self.instance.lead
        self.fields["lead"] = forms.ModelChoiceField(
            Lead.objects.filter(pk=lead.pk),
            disabled=True,
            label="Потенциальный клиент",
            empty_label=None,
        )
        available = Contract.objects.filter(
            Q(customer__isnull=True) | Q(pk=self.instance.contract_id),
            product_id=lead.advertisement.product_id,
        )
        self.fields["contract"] = forms.ModelChoiceField(available, label="Контракт")

    def clean_contract(self) -> Contract:
        """Блокируем только выбранный договор, затем повторно проверяем связь."""
        selected: Contract = self.cleaned_data["contract"]
        try:
            contract = Contract.objects.select_for_update().get(pk=selected.pk)
        except Contract.DoesNotExist as error:
            raise forms.ValidationError("Контракт удалён.") from error
        if (
            Customer.objects.filter(contract=contract)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise forms.ValidationError("Контракт уже занят.")
        return contract

    def clean_lead(self) -> Lead:
        """Отклоняем попытку отправить другое значение заблокированного поля."""
        lead = self.instance.lead
        if self.data.get("lead", str(lead.pk)) != str(lead.pk):
            raise forms.ValidationError("Нельзя подменять выбранного клиента.")
        return lead


class ConversionForm(CustomerForm):
    """Подписанный выбор сохраняется при переходе на общий адрес отправки."""

    selection = forms.CharField(widget=forms.HiddenInput)
